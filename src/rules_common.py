"""Shared constructors for the jurisdiction rulebooks."""

from __future__ import annotations

from .ladders import L  # noqa: F401  (re-exported for the rule modules)


def rule(rid, severity, statute, title, risk, fix, patterns, terms=None, weight=None):
    return {
        "id": rid,
        "severity": severity,
        "weight": weight if weight is not None else (24 if severity == "high" else 10),
        "statute": statute,
        "title": title,
        "risk": risk,
        "fix": fix,
        "patterns": patterns,
        "terms": terms or [],
    }


def missing(mid, severity, statute, title, why, fix):
    return {
        "id": mid,
        "severity": severity,
        "statute": statute,
        "title": title,
        "why": why,
        "fix": fix,
    }
