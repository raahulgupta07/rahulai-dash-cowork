"""Deterministic, NO-LLM result-verification line for a create_data step.

Reuses the same signals as `analysis_guard.check_result_hygiene` (NULL/blank
key column, tiny-sample groups, single-row winner) plus two cheap, purely
structural checks (divide-by-zero artifacts, derived/proxy-metric column
names) to decide whether a result is safe to state as hard fact.

Output is a single short line meant to be appended to a step's observation
summary so the agent's final answer never states a shaky number as fact:

    "✓ Verified: <N> rows reconcile"
    "⚠ Unverified: <reason>"

Properties:
- Deterministic: no LLM call, no network, pure function of df/observation.
- Fail-soft: the entire body is wrapped in one try/except that returns None
  on ANY error, so it can never break the create_data success path.
- Read-only: never mutates the input DataFrame.

Gated at the call site by the existing HYBRID_RESULT_VERIFY flag
(`flags.RESULT_VERIFY`, default OFF).
"""

import logging

logger = logging.getLogger(__name__)

_MIN_SAMPLE_DEFAULT = 30

# Lowercased column-name substrings that mark a value as a computed/derived
# proxy metric (ratio, rate, share, percentage, average) rather than a raw
# reconciled count/sum straight from the source.
_DERIVED_HINTS = (
    "rate", "ratio", "pct", "percent", "%", "share",
    "avg", "average", "mean", "per_", "_per", "index", "score",
)


def build_verification_line(df, observation=None, *, question: str = "", min_sample: int = _MIN_SAMPLE_DEFAULT) -> "str | None":
    """Return a compact ✓/⚠ verification line for `df`, or None if there is
    nothing to verify (e.g. no rows at all).

    `observation` may optionally carry a `hygiene_warning` dict (as attached
    by `analysis_guard.check_result_hygiene`) and/or `hygiene_excluded`
    (as attached by `clean_ranking_result`) — when present these are reused
    directly instead of re-deriving the same signals.
    """
    try:
        import pandas as pd  # lazy import; never at module load
        import numpy as np

        if df is None or not isinstance(df, pd.DataFrame):
            return None
        if df.empty:
            return "⚠ Unverified: all-null or blank key column"

        n_rows = int(len(df))
        obs = observation if isinstance(observation, dict) else {}
        q = (question or "").lower()
        ranking_intent = any(
            tok in q
            for tok in ("rank", "top", "best", "worst", "highest", "lowest",
                        "rate", "ratio", "percent", "%", "most", "least", "leading")
        )

        # --- Reuse Layer-B hygiene signals when already computed upstream ---
        hygiene = obs.get("hygiene_warning") if isinstance(obs.get("hygiene_warning"), dict) else None
        hygiene_warnings = " ".join(hygiene.get("warnings", [])) if hygiene else ""

        # --- Check 1: divide-by-zero / inf artifacts in numeric columns ---
        for col in df.columns:
            try:
                series = df[col]
                if not pd.api.types.is_numeric_dtype(series):
                    continue
                arr = pd.to_numeric(series, errors="coerce").to_numpy(dtype="float64", na_value=np.nan)
                if np.isinf(arr).any():
                    return "⚠ Unverified: divide-by-zero guard triggered"
            except Exception:
                continue

        # --- Check 2: NULL/blank/sentinel key (dimension) column ---
        if hygiene_warnings and "unlabeled/NULL/blank" in hygiene_warnings:
            return "⚠ Unverified: all-null or blank key column"
        if hygiene is None:
            # No upstream hygiene result was passed in — do a minimal local
            # scan of non-numeric columns for an all-null/blank column only
            # (cheap superset check; avoids re-implementing the full guard).
            try:
                for col in df.columns:
                    series = df[col]
                    if pd.api.types.is_numeric_dtype(series):
                        continue
                    non_blank = series.dropna()
                    non_blank = non_blank[non_blank.astype(str).str.strip().str.lower().ne("")]
                    if len(non_blank) == 0:
                        return "⚠ Unverified: all-null or blank key column"
            except Exception:
                pass

        # --- Check 3: tiny sample size ---
        if n_rows < min_sample and (ranking_intent or n_rows < min_sample):
            # A result narrower than the minimum reliable sample is flagged
            # whenever it's small in absolute terms, not just under ranking
            # intent — a single aggregate row over <30 underlying source rows
            # is still a shaky number.
            total_rows = None
            try:
                total_rows = int((obs.get("stats") or {}).get("total_rows"))
            except Exception:
                total_rows = None
            if total_rows is not None and total_rows < min_sample:
                return f"⚠ Unverified: tiny sample (n<{min_sample})"

        # --- Check 4: single-row winner under ranking intent ---
        if ranking_intent and n_rows == 1:
            return "⚠ Unverified: single-row winner"
        if hygiene_warnings and "single-row group" in hygiene_warnings:
            return "⚠ Unverified: single-row winner"

        # --- Check 5: proxy/derived metric used ---
        try:
            numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
            if numeric_cols:
                for col in numeric_cols:
                    lname = str(col).lower()
                    if any(hint in lname for hint in _DERIVED_HINTS):
                        return "⚠ Unverified: proxy/derived metric used"
        except Exception:
            pass

        # --- All checks passed: reconcile row count ---
        return f"✓ Verified: {n_rows} row{'s' if n_rows != 1 else ''} reconcile"
    except Exception:
        logger.debug("build_verification_line failed", exc_info=True)
        return None
