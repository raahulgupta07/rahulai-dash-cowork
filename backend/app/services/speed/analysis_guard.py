"""Deterministic Layer-B post-result hygiene guard.

This is the NO-LLM backstop for analysis hygiene. Layer A is the prompt-side
instruction set that tells the code-gen model to exclude NULL/blank/sentinel
categories, apply minimum-sample filters, and not crown single-row winners.
When the model ignores those rules, THIS module inspects the already-computed
result DataFrame and attaches a plain-text WARNING to the observation the agent
reads next.

Properties:
- Connector-agnostic: operates purely on a pandas result DataFrame.
- Deterministic: no LLM call, no network.
- Fail-soft: the entire body is wrapped in one try/except that returns None on
  ANY error, so it can never break the create_data success path.

Gated by the existing HYBRID_ANALYSIS_HYGIENE flag at the call site.
"""

import logging

logger = logging.getLogger(__name__)

# Case-insensitive exact-match sentinels for an unlabeled/blank category.
_SENTINELS = {
    "n/a", "na", "-", "--", "null", "none", "nan",
    "unknown", "undefined", "", "?",
}

# Substrings in the question that signal a ranking / rate intent.
_RANK_INTENT = (
    "rank", "top", "best", "worst", "highest", "lowest",
    "rate", "ratio", "percent", "%", "most", "least", "leading",
)

# Lowercased-name substrings that mark a column as a group "count".
_COUNT_HINTS = ("count", "total_calls", "total", "n_rows", "rows", "num", "n_")


def _is_blank_or_sentinel(value) -> bool:
    """True when `value` is a NULL/NaN/blank/whitespace/sentinel category marker.

    Shared by the Layer-B warning guard and the Layer-B2 hard-clean so both use
    the exact same definition of an "unlabeled" category. Never raises.
    """
    try:
        import pandas as pd  # lazy import; never at module load

        if value is None:
            return True
        try:
            if pd.isna(value):
                return True
        except (TypeError, ValueError):
            pass
        if isinstance(value, str):
            # `_SENTINELS` contains "" so a blank/whitespace-only string matches.
            if value.strip().lower() in _SENTINELS:
                return True
    except Exception:
        return False
    return False


def check_result_hygiene(df, *, question: str = "", min_sample: int = 30) -> "dict | None":
    """Inspect an aggregated/ranked result DataFrame for data-quality red flags.

    Returns a dict {"warnings": [...], "note": "..."} when any red flag is found,
    else None. Never raises.
    """
    try:
        import pandas as pd  # lazy import; never at module load

        if df is None or not isinstance(df, pd.DataFrame) or df.empty:
            return None

        q = (question or "").lower()
        ranking_intent = any(tok in q for tok in _RANK_INTENT)

        warnings: list[str] = []

        # --- Check 1: NULL / blank / sentinel category in a dimension column ---
        # Always runs (even without ranking intent).
        null_cols_reported = 0
        for col in df.columns:
            if null_cols_reported >= 3:
                break
            try:
                series = df[col]
                # Only non-numeric (dimension) columns.
                if pd.api.types.is_numeric_dtype(series):
                    continue
                offending = None
                for val in series.tolist():
                    if _is_blank_or_sentinel(val):
                        offending = val.strip() if (isinstance(val, str) and val.strip()) else ""
                        break
                if offending is not None:
                    shown_value = offending if offending != "" else "blank"
                    warnings.append(
                        f"Result column '{col}' contains an unlabeled/NULL/blank "
                        f"category ('{shown_value}') — exclude it or label it "
                        f"'Unknown'; do NOT report a null/blank bucket as a top or "
                        f"bottom performer."
                    )
                    null_cols_reported += 1
            except Exception:
                continue

        # --- Check 2: small-sample groups (needs ranking/rate intent) ---
        if ranking_intent:
            count_col = None
            for col in df.columns:
                try:
                    if not pd.api.types.is_numeric_dtype(df[col]):
                        continue
                    lname = str(col).lower()
                    if lname == "n" or any(h in lname for h in _COUNT_HINTS):
                        count_col = col
                        break
                except Exception:
                    continue
            if count_col is not None:
                try:
                    below = df[pd.to_numeric(df[count_col], errors="coerce") < min_sample]
                    k = int(below.shape[0])
                    if k > 0:
                        warnings.append(
                            f"{k} group(s) have fewer than {min_sample} rows in column "
                            f"'{count_col}' — too small to rank reliably by rate; apply a "
                            f"minimum-sample filter or flag them low-confidence."
                        )
                except Exception:
                    pass

        # --- Check 3: single-row winner (needs ranking intent) ---
        if ranking_intent and len(df) == 1:
            warnings.append(
                "Only one group in the result — a single-row group should not be "
                "crowned as the top/best."
            )

        if not warnings:
            return None

        return {
            "warnings": warnings,
            "note": (
                "Data-quality guard flagged the result. Re-run excluding "
                "NULL/blank/sentinel categories and groups below the minimum sample, "
                "then state the exclusions in your answer."
            ),
        }
    except Exception:
        logger.debug("check_result_hygiene failed", exc_info=True)
        return None


def clean_ranking_result(df, *, question: str = ""):
    """Layer B2 — hard fix. Drop rows whose grouping dimension is NULL/blank/
    sentinel from a ranking/top-N result so a junk bucket cannot win.

    Returns (cleaned_df, excluded) where `excluded` is None if nothing was
    dropped, else a dict {rows_dropped:int, columns:[...], sample_values:[...],
    note:str}. NEVER raises -> on any error returns (df, None) (original df).
    Only acts when the question shows ranking/rate intent AND there are >1 rows
    (dropping from a single-row or non-ranking result is unsafe/pointless).

    Row removal only: never re-ranks, re-sorts, or recomputes a 'rank' column.
    """
    try:
        import pandas as pd  # lazy import; never at module load

        if df is None or not isinstance(df, pd.DataFrame) or df.empty:
            return (df, None)

        # Ranking/rate intent required; a single-row result is nothing to rank.
        q = (question or "").lower()
        if not any(tok in q for tok in _RANK_INTENT):
            return (df, None)
        if len(df) <= 1:
            return (df, None)

        # Candidate DIMENSION columns = non-numeric (object/string dtype).
        dim_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
        if not dim_cols:
            return (df, None)

        # Rows to DROP = any row where ANY dimension column is blank/sentinel.
        mask = pd.Series(False, index=df.index)
        triggered_cols: list[str] = []
        samples: list[str] = []
        for col in dim_cols:
            col_mask = df[col].map(_is_blank_or_sentinel).fillna(True).astype(bool)
            if not col_mask.any():
                continue
            triggered_cols.append(str(col))
            for val in df.loc[col_mask, col].tolist():
                if len(samples) >= 3:
                    break
                if _is_blank_or_sentinel(val) and not (isinstance(val, str) and val.strip()):
                    samples.append("(blank)")
                else:
                    samples.append(str(val))
            mask = mask | col_mask

        n = int(mask.sum())
        if n <= 0:
            return (df, None)

        cleaned = df[~mask].copy()
        note = (
            f"Auto-excluded {n} row(s) with a NULL/blank/unlabeled value in "
            f"column(s) {triggered_cols} before ranking."
        )
        return (
            cleaned,
            {
                "rows_dropped": n,
                "columns": triggered_cols,
                "sample_values": samples[:3],
                "note": note,
            },
        )
    except Exception:
        logger.debug("clean_ranking_result failed", exc_info=True)
        return (df, None)
