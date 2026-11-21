"""Kaynak hash'leri ve beklenen ağaç yollarıyla #74 incelemesini tekrarlar.

Ham belgeleri indirmez; manifestteki doc_id.txt dosyalarını yerel klasörden okur.
"""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from trchunk.core import Document
from trchunk.text.structure import parse_structure


def _has_path(node, prefixes):
    if not prefixes:
        return True
    return any(
        child.label.startswith(prefixes[0]) and _has_path(child, prefixes[1:])
        for child in node.children
    )


def check_review(manifest_path: Path, texts_dir: Path) -> list[dict]:
    """Dosya kimliğini, tüm kaynak aralıklarını ve seçilen hiyerarşileri doğrular."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    summaries = []
    for entry in manifest["documents"]:
        doc_id = entry["doc_id"]
        if Path(doc_id).name != doc_id or "/" in doc_id or "\\" in doc_id:
            raise ValueError(f"Geçersiz doc_id: {doc_id}")
        with (texts_dir / f"{doc_id}.txt").open(encoding="utf-8", newline="") as handle:
            text = handle.read()
        if hashlib.sha256(text.encode("utf-8")).hexdigest() != entry["sha256"]:
            raise ValueError(f"{doc_id}: kaynak hash'i uyuşmuyor")
        doc = Document(doc_id, text)
        settings = {"repeated_headers": tuple(entry.get("repeated_headers", []))}
        root = parse_structure(doc, **settings)
        blocks = list(root.iter_blocks())
        if root.start_char != 0 or root.end_char != len(text):
            raise ValueError(f"{doc_id}: kök konumu uyuşmuyor")
        cursor = 0
        for node in blocks:
            if node.start_char != cursor:
                raise ValueError(f"{doc_id}: bloklar arasında boşluk veya örtüşme")
            cursor = node.content_end_char
        if cursor != len(text) or "".join(text[n.start_char:n.content_end_char] for n in blocks) != text:
            raise ValueError(f"{doc_id}: kaynak metin yeniden kurulamıyor")
        for node in root.iter_nodes():
            if not 0 <= node.start_char <= node.content_end_char <= node.end_char <= len(text):
                raise ValueError(f"{doc_id}: geçersiz düğüm konumu")
            cursor = node.content_end_char
            for child in node.children:
                if not cursor <= child.start_char < child.end_char <= node.end_char:
                    raise ValueError(f"{doc_id}: ebeveyn veya kardeş aralıkları uyuşmuyor")
                cursor = child.end_char
        for expected in entry["expected_paths"]:
            # Beklenen yol kökte başlayabilir veya bir bölümün altında bulunabilir.
            if not any(_has_path(node, expected) for node in root.iter_nodes()):
                raise ValueError(f"{doc_id}: beklenen yol bulunamadı: {expected}")
        if root != parse_structure(doc, **settings):
            raise ValueError(f"{doc_id}: çıktı deterministik değil")
        summaries.append({
            "doc_id": doc_id, "characters": len(text), "sha256": entry["sha256"],
            "counts": dict(Counter(n.kind for n in blocks)),
            "checked_paths": entry["expected_paths"], "status": "passed",
        })
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("texts_dir", type=Path)
    parser.add_argument("--output", type=Path, help="İsteğe bağlı JSON sonuç dosyası")
    args = parser.parse_args()
    result = check_review(args.manifest, args.texts_dir)
    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
