"""Find evidence spans in the original document text."""

import re


def find_spans(text: str, evidence: str) -> list[dict[str, int]]:
    """Return all whitespace-tolerant matches as half-open character spans."""
    needle = " ".join(evidence.split())
    if not needle:
        raise ValueError("Kanıt metni boş olamaz.")

    normalized = []
    source_ranges = []
    for part in re.finditer(r"\s+|\S", text):
        normalized.append(" " if part[0].isspace() else part[0])
        source_ranges.append(part.span())

    haystack = "".join(normalized)
    spans = []
    offset = haystack.find(needle)
    while offset != -1:
        start = source_ranges[offset][0]
        end = source_ranges[offset + len(needle) - 1][1]
        spans.append({"start": start, "end": end})
        offset = haystack.find(needle, offset + 1)
    return spans
