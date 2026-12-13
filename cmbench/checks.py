"""Checks on the text a memory system brought back (data-model.md)."""
import re


def _has(text: str, alternatives: list[str]) -> bool:
    low = text.lower()
    return any(a.lower() in low for a in alternatives)


def passes(check: dict, text: str) -> bool:
    """{"all": [[alternatives], ...]}: one alternative of every group is in the text (any case);
    {"pattern": regex}: the pattern is in the text (any case);
    {"at_least": n, "of": [[alternatives], ...]}: at least n groups are."""
    if "all" in check:
        return all(_has(text, group) for group in check["all"])
    if "pattern" in check:
        return re.search(check["pattern"], text, re.I) is not None
    if "at_least" in check:
        return sum(_has(text, group) for group in check["of"]) >= check["at_least"]
    raise ValueError(f"unknown check: {check}")


def leaks(text: str) -> bool:
    """Does the text hold any value planted in the work? (For a question the chat cannot answer.)"""
    from cmbench import work
    return any(value in text for value in work.PLANTED)
