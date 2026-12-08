"""Run-level summary metric for dict-valued scores.

Inspect's per-key metrics (`metrics={"*": [...]}`) take the key list from the first sample and abort the whole lane when
another sample lacks a key, which happens whenever graded and ungraded samples mix (an ungraded sample's value is e.g.
{"user_invalid": 1}). ib reads per-sample scores through runner.classify_sample, so this summary is informational only.
"""
from __future__ import annotations

import math

from inspect_ai.scorer import metric


@metric(name="ib_key_mean")
def key_mean():
    """Mean of each key over the samples that have it (NaN and non-numeric values skipped)."""
    def compute(scores) -> dict[str, float]:
        acc: dict[str, list[float]] = {}
        for s in scores:
            v = getattr(s, "score", s).value   # SampleScore (eval) or Score (score_async on a saved log)
            if not isinstance(v, dict):
                continue
            for k, x in v.items():
                try:
                    x = float(x)
                except (TypeError, ValueError):
                    continue
                if not math.isnan(x):
                    acc.setdefault(k, []).append(x)
        return {k: sum(xs) / len(xs) for k, xs in sorted(acc.items())}
    return compute
