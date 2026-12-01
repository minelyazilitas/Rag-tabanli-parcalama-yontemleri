"""C6: belge özelliklerinden açıklanabilir strateji ve token bütçesi seçimi."""

from __future__ import annotations

import copy
import hashlib
import json
import logging
import math
import operator
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from numbers import Real

from trchunk.chunking.base import BaseChunker
from trchunk.chunking.features import _default_embedder, extract_features
from trchunk.chunking.recursive import RecursiveChunker
from trchunk.chunking.registry import register
from trchunk.chunking.semantic import SemanticChunker
from trchunk.chunking.structure import StructureChunker
from trchunk.config import PROJECT_ROOT, load_config
from trchunk.core import Chunk, Document
from trchunk.text.sentences import split_sentences
from trchunk.text.similarity import PassageEmbedder
from trchunk.text.tokens import count_tokens as shared_count_tokens

DEFAULT_POLICY = PROJECT_ROOT / "configs" / "c6.yaml"
_LOGGER = logging.getLogger(__name__)
_METHODS = {"C2", "C4", "C5"}
DEFAULT_COMPONENTS = {
    "structural_boundaries": True,
    "semantic_transitions": True,
    "adaptive_size": True,
    "overlap": True,
    "strategy_selection": True,
}
_OPS = {"gte": operator.ge, "gt": operator.gt, "lte": operator.le, "lt": operator.lt}
_FEATURES = {
    "structural_density", "heading_density", "article_density", "numbered_list_density", "table_ratio",
    "token_count", "paragraph_count", "sentence_count", "average_paragraph_length", "average_sentence_length",
    "topic_transition_density", "sentence_boundary_count", "mean_sentence_similarity",
}


def _positive_int(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} pozitif bir tam sayı olmalı")
    return value


def _finite(value, name):
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
        raise ValueError(f"{name} sonlu bir sayı olmalı")
    return value


def _validate_policy(policy: dict) -> None:
    required = {
        "fallback_method", "fixed_method", "default_chunk_size", "overlap", "strategy_rules", "size_rules",
        "semantic", "structure", "components",
    }
    if set(policy) != required:
        raise ValueError(f"C6 ayar alanları eksik veya bilinmeyen: {sorted(set(policy) ^ required)}")
    if not isinstance(policy["fallback_method"], str) or policy["fallback_method"] not in _METHODS:
        raise ValueError("fallback_method C2, C4 veya C5 olmalı")
    if not isinstance(policy["fixed_method"], str) or policy["fixed_method"] not in _METHODS:
        raise ValueError("fixed_method C2, C4 veya C5 olmalı")
    if set(policy["components"]) != set(DEFAULT_COMPONENTS) or not all(
        isinstance(value, bool) for value in policy["components"].values()
    ):
        raise ValueError("components yalnız bilinen bileşen adlarını ve boolean değerleri içermeli")
    _positive_int(policy["default_chunk_size"], "default_chunk_size")
    if not 0 <= _finite(policy["overlap"], "overlap") < 1:
        raise ValueError("overlap [0, 1) aralığında olmalı")
    for key, target in (("strategy_rules", "method"), ("size_rules", "chunk_size")):
        if not isinstance(policy[key], list):
            raise ValueError(f"{key} bir liste olmalı")
        names = {"fallback", "default", "fixed_size", "fixed_strategy"}
        for rule in policy[key]:
            if not isinstance(rule, dict) or set(rule) != {"name", "when", target}:
                raise ValueError(f"{key}: her kural name, when, {target} alanlarını içermeli")
            name = rule["name"]
            if not isinstance(name, str) or not name.strip() or name in names:
                raise ValueError(f"{key}: kural adları boş olmayan, benzersiz metinler olmalı")
            names.add(name)
            if target == "method" and (not isinstance(rule[target], str) or rule[target] not in _METHODS):
                raise ValueError("Kural yöntemi C2, C4 veya C5 olmalı")
            if target == "chunk_size":
                _positive_int(rule[target], "Kural chunk_size")
            conditions = rule["when"]
            if not isinstance(conditions, dict) or not conditions:
                raise ValueError("when boş olmayan bir özellik sözlüğü olmalı")
            for feature, checks in conditions.items():
                if feature not in _FEATURES or not isinstance(checks, dict) or not checks:
                    raise ValueError(f"Geçersiz C6 özellik koşulu: {feature}")
                for op, threshold in checks.items():
                    if op not in _OPS:
                        raise ValueError(f"Bilinmeyen C6 karşılaştırması: {op}")
                    _finite(threshold, f"{feature}.{op}")
    semantic, structure = policy["semantic"], policy["structure"]
    if not isinstance(semantic, dict) or set(semantic) != {"threshold_mode", "threshold", "min_chunk_ratio"}:
        raise ValueError("semantic: threshold_mode, threshold, min_chunk_ratio gerekli")
    mode = semantic["threshold_mode"]
    if mode not in ("fixed", "percentile"):
        raise ValueError("semantic.threshold_mode fixed veya percentile olmalı")
    lo, hi = (-1, 1) if mode == "fixed" else (0, 100)
    if not lo <= _finite(semantic["threshold"], "semantic.threshold") <= hi:
        raise ValueError("semantic.threshold seçilen modun aralığında olmalı")
    if not 0 < _finite(semantic["min_chunk_ratio"], "min_chunk_ratio") <= 1:
        raise ValueError("min_chunk_ratio (0, 1] aralığında olmalı")
    if (
        not isinstance(structure, dict) or set(structure) != {"include_heading_in_embedding"}
        or not isinstance(structure["include_heading_in_embedding"], bool)
    ):
        raise ValueError("structure.include_heading_in_embedding bir boolean olmalı")


def _first_match(rules, features):
    for rule in rules:
        if all(features[feature] is not None and _OPS[op](features[feature], threshold)
               for feature, checks in rule["when"].items() for op, threshold in checks.items()):
            return rule
    return None


@dataclass(frozen=True)
class StrategyDecision:
    doc_id: str
    source_sha256: str
    method: str
    chunk_size: int
    requested_chunk_size: int
    size_capped: bool
    overlap: float
    strategy_rule: str
    size_rule: str
    policy_sha256: str
    features: dict
    components: dict[str, bool]
    candidate_method: str
    method_override: str | None
    requested_overlap: float


@register("C6")
class AdaptiveChunker(BaseChunker):
    """İlk eşleşen kurala göre C2/C4/C5 çalıştır; metin ve kaynak aralıklarını koru.

    policy configs/c6.yaml içindeki c6 sözlüğüdür; verilmezse o dosya okunur.
    chunk_size verilirse uyarlanabilir boyutların hepsine sert üst sınır koyar.
    Verilmezse yapılandırılmış boyutların en büyüğü üst sınırdır. Overlap,
    seçilen gerçek boyuta göre alt yöntemde hesaplanır. Kategori/sorgu yoktur.
    components kısmi bir boolean sözlüğüyle politikadaki A1-A5 anahtarlarını
    ezer. Kapatılan C5/C4 bileşenleri, sabit yöntem seçilse bile C2'ye düşer.
    """

    def __init__(
        self, chunk_size: int | None = None, overlap: float | None = None, *,
        policy: Mapping | None = None, embedder: PassageEmbedder | None = None,
        components: Mapping[str, bool] | None = None,
        count_tokens: Callable[[str], int] = shared_count_tokens,
        similarity_threshold: float | None = None, window_size: int | None = None,
    ):
        policy = load_config(DEFAULT_POLICY)["c6"] if policy is None else policy
        if not isinstance(policy, Mapping):
            raise ValueError("policy bir C6 ayar sözlüğü olmalı")
        self._policy = copy.deepcopy(dict(policy))
        configured = self._policy.get("components", {})
        if not isinstance(configured, Mapping) or (components is not None and not isinstance(components, Mapping)):
            raise ValueError("components bir bileşen ayar sözlüğü olmalı")
        self._policy["components"] = {**DEFAULT_COMPONENTS, **configured, **(components if components is not None else {})}
        self._policy.setdefault("fixed_method", "C2")
        _validate_policy(self._policy)
        maximum = max([self._policy["default_chunk_size"], *[r["chunk_size"] for r in self._policy["size_rules"]]])
        cap = maximum if chunk_size is None else _positive_int(chunk_size, "chunk_size")
        overlap = self._policy["overlap"] if overlap is None else _finite(overlap, "overlap")
        if not 0 <= overlap < 1:
            raise ValueError("overlap [0, 1) aralığında olmalı")
        self.requested_overlap = float(overlap)
        super().__init__(cap, float(overlap) if self._policy["components"]["overlap"] else 0.0)
        if not callable(count_tokens) or (embedder is not None and not callable(getattr(embedder, "embed_passages", None))):
            raise TypeError("count_tokens ve embedder.embed_passages çağrılabilir olmalı")
        self.embedder, self.count_tokens = embedder, count_tokens
        self.similarity_threshold, self.window_size = similarity_threshold, window_size
        raw = json.dumps(self._policy, sort_keys=True, ensure_ascii=False, allow_nan=False)
        self.policy_sha256 = hashlib.sha256(raw.encode()).hexdigest()

    @property
    def policy(self) -> dict:
        """Dışarıdaki ayar değişikliği mevcut kararların hash'ini bozmamalı."""
        return copy.deepcopy(self._policy)

    @property
    def components(self) -> dict[str, bool]:
        return self._policy["components"].copy()

    def select(self, doc: Document) -> StrategyDecision:
        features = extract_features(
            doc, embedder=self.embedder, count_tokens=self.count_tokens,
            similarity_threshold=self.similarity_threshold, window_size=self.window_size,
            include_semantic=self._policy["components"]["semantic_transitions"],
        )
        components = self.components
        strategy = _first_match(self._policy["strategy_rules"], features) if components["strategy_selection"] else None
        size = _first_match(self._policy["size_rules"], features) if components["adaptive_size"] else None
        candidate = (strategy["method"] if strategy else self._policy["fallback_method"]) if components["strategy_selection"] else (
            self._policy["fixed_method"]
        )
        method, override = candidate, None
        if candidate == "C5" and not components["structural_boundaries"]:
            method, override = "C2", "structural_boundaries_disabled"
        elif candidate == "C4" and not components["semantic_transitions"]:
            method, override = "C2", "semantic_transitions_disabled"
        requested = size["chunk_size"] if size else self._policy["default_chunk_size"]
        decision = StrategyDecision(
            doc.doc_id, hashlib.sha256(doc.text.encode()).hexdigest(), method, min(requested, self.chunk_size),
            requested, requested > self.chunk_size, self.overlap,
            (strategy["name"] if strategy else "fallback") if components["strategy_selection"] else "fixed_strategy",
            (size["name"] if size else "default") if components["adaptive_size"] else "fixed_size",
            self.policy_sha256, features, components, candidate, override, self.requested_overlap,
        )
        _LOGGER.info("C6 %s", json.dumps(asdict(decision), ensure_ascii=False, allow_nan=False))
        return decision

    def chunk_with_decision(self, doc: Document) -> tuple[list[Chunk], StrategyDecision]:
        decision = self.select(doc)
        if not doc.text.strip():
            return [], decision
        common = {"chunk_size": decision.chunk_size, "overlap": decision.overlap, "count_tokens": self.count_tokens}
        if decision.method == "C5":
            delegate = StructureChunker(
                **common, **self._policy["structure"], sentence_splitter=split_sentences,
            )
        elif decision.method == "C4":
            semantic = self._policy["semantic"]
            delegate = SemanticChunker(
                **common, embedder=self.embedder if self.embedder is not None else _default_embedder(),
                threshold_mode=semantic["threshold_mode"], threshold=semantic["threshold"],
                min_chunk_size=max(1, int(decision.chunk_size * semantic["min_chunk_ratio"])),
                window_size=decision.features["similarity_window_size"],
            )
        else:
            delegate = RecursiveChunker(**common)
        chunks = [self.make_chunk(
            doc, i, chunk.start_char, chunk.end_char,
            **{**chunk.metadata, "method": self.name, "selected_method": decision.method,
               "selected_chunk_size": decision.chunk_size, "chunk_size": decision.chunk_size,
               "requested_chunk_size": decision.requested_chunk_size,
               "size_capped": decision.size_capped, "strategy_rule": decision.strategy_rule,
               "size_rule": decision.size_rule, "policy_sha256": decision.policy_sha256,
               "components": decision.components.copy(), "candidate_method": decision.candidate_method,
               "method_override": decision.method_override,
               "overlap": decision.overlap, "requested_overlap": decision.requested_overlap},
        ) for i, chunk in enumerate(delegate.chunk(doc))]
        return chunks, decision

    def chunk(self, doc: Document) -> list[Chunk]:
        return self.chunk_with_decision(doc)[0]
