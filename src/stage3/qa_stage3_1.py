# src/stage3/qa_stage3_1.py
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class QAConfig:
    abs_tol: float = 0.85
    pct_tol: float = 0.02  # 2%
    factor_first_n: int = 10
    factor_spread_eps: float = 1e-4  # contract-level consistency flag threshold


def _to_num(series: pd.Series) -> pd.Series:
    """
    Convert currency-like strings to numeric:
    - strips $ and commas
    - coercion errors -> NaN
    """
    if series is None:
        return pd.Series(dtype="float64")
    s = series.astype("string")
    s = s.str.replace("$", "", regex=False).str.replace(",", "", regex=False).str.strip()
    return pd.to_numeric(s, errors="coerce")


def apply_stage3_1_qa(
    df_apu: pd.DataFrame,
    component_cols=None,
    config: QAConfig = QAConfig(),
    print_summary: bool = True,
) -> pd.DataFrame:
    """
    Adds Stage 3.1 QA columns in-place style (returns a copy with new columns).

    Rules:
    - Missing component values are treated as 0.
    - CD and PU are mandatory. Missing/non-numeric => fail with reason.
    - Component sum check: abs(sum_components - CD) <= 0.02
    - Factor computed from first 10 valid rows (CD != 0 and both numeric): median(PU/CD)
      Then per-row PU check: abs(factor*CD - PU) <= 0.02
    """
    if df_apu is None or df_apu.empty:
        return df_apu

    df = df_apu.copy()

    # Identify component columns if not provided
    base_exclude = {
        # identifiers
        "apu_key", "source_file",

        # required extracted totals
        "costo_directo", "precio_unitario",

        # QA outputs (so they never get re-summed)
        "sum_componentes", "delta_cd", "pass_cd", "fail_reason_cd",
        "pu_pred", "delta_pu", "pass_pu", "fail_reason_pu",
        "pass_all",

        # QA metadata
        "qa_component_configured", "qa_component_present", "qa_component_missing",
        "qa_all_components_present", "qa_missing_component_cols",

        # optional factor columns if you kept them
        "factor", "factor_min", "factor_max", "factor_spread", "factor_inconsistent",
    }

    if component_cols is None:
        # Use the DataFrame headers (the same ones Excel will have)
        component_cols = [c for c in df.columns if c not in base_exclude]
    else:
        component_cols = list(component_cols)

    # inside apply_stage3_1_qa(...)

    # --- Normalize numeric fields ---
    cd = _to_num(df.get("costo_directo"))
    pu = _to_num(df.get("precio_unitario"))

    # --- Components: robust vectorized sum (missing treated as 0) ---
    present_cols = [c for c in component_cols if c in df.columns]

    if len(present_cols) == 0:
        df["sum_componentes"] = 0.0
    else:
        comp_df = pd.DataFrame({c: _to_num(df[c]) for c in present_cols})
        df["sum_componentes"] = comp_df.fillna(0.0).sum(axis=1)

    # --- CD check ---
    df["delta_cd"] = df["sum_componentes"] - cd
    df["delta_cd_pct"] = df["delta_cd"].abs() / cd
    df["fail_reason_cd"] = ""
    df.loc[cd.isna(), "fail_reason_cd"] = "FAIL_CD_MISSING"
    
    df["pass_cd"] = (
        cd.notna() &
        (cd != 0) &
        (
            (df["delta_cd"].abs() <= config.abs_tol)
            | (df["delta_cd_pct"] <= config.pct_tol)
        )
    )

    # --- Factor from first 10 valid rows (same rule as agreed) ---
    valid_for_factor = cd.notna() & pu.notna() & (cd != 0)
    valid_idx = df.index[valid_for_factor].tolist()
    first_n_idx = valid_idx[: config.factor_first_n]

    factor = None
    factor_min = np.nan
    factor_max = np.nan
    factor_spread = np.nan
    factor_inconsistent = False

    if len(first_n_idx) > 0:
        factors = (pu.loc[first_n_idx] / cd.loc[first_n_idx]).astype("float64")
        factors = factors.replace([np.inf, -np.inf], np.nan).dropna()
        if len(factors) > 0:
            factor = float(np.median(factors.to_numpy()))
            factor_min = float(np.min(factors.to_numpy()))
            factor_max = float(np.max(factors.to_numpy()))
            factor_spread = float(factor_max - factor_min)
            factor_inconsistent = bool(factor_spread > config.factor_spread_eps)

    # --- PU check: use sum_componentes as the base (per your rule) ---
    df["fail_reason_pu"] = ""
    df.loc[pu.isna(), "fail_reason_pu"] = "FAIL_PU_MISSING"
    df.loc[cd.isna(), "fail_reason_pu"] = "FAIL_CD_MISSING"
    df.loc[(cd.notna()) & (cd == 0), "fail_reason_pu"] = "FAIL_CD_ZERO"

    df["factor"] = factor if factor is not None else np.nan
    df["factor_min"] = factor_min
    df["factor_max"] = factor_max
    df["factor_spread"] = factor_spread
    df["factor_inconsistent"] = factor_inconsistent

    if factor is None:
        df["pu_pred"] = np.nan
        df["delta_pu"] = np.nan
        df["delta_pu_pct"] = np.nan
        df.loc[df["fail_reason_pu"] == "", "fail_reason_pu"] = "FAIL_FACTOR_UNAVAILABLE"
        df["pass_pu"] = False
    else:
        df["pu_pred"] = factor * df["sum_componentes"]
        df["delta_pu"] = df["pu_pred"] - pu
        df["delta_pu_pct"] = df["delta_pu"].abs() / pu

        df["pass_pu"] = (
            pu.notna() &
            (pu != 0) &
            (
                (df["delta_pu"].abs() <= config.abs_tol)
                | (df["delta_pu_pct"] <= config.pct_tol)
            )
        )
        
        df.loc[(df["fail_reason_pu"] == "") & (~df["pass_pu"]), "fail_reason_pu"] = "FAIL_PU_TOL"

    if print_summary:
        # rates (single print)
        pass_numeric = df["pass_cd"] & df["pass_pu"]
        pass_all_rate = float(pass_numeric.mean())
        cd_missing_rate = float(cd.isna().mean())
        pu_missing_rate = float(pu.isna().mean())

        print("[Stage 3.1 QA] pass_all rate:", pass_all_rate)
        print("[Stage 3.1 QA] costo_directo missing-rate:", cd_missing_rate)
        print("[Stage 3.1 QA] precio_unitario missing-rate:", pu_missing_rate)

        # --- CONCEPTO QA (blank or not) ---
    # Treat missing, empty, or whitespace-only as blank
    concepto_series = df.get("concepto")
    if concepto_series is None:
        df["concepto_blank"] = True
        df["pass_concepto"] = False
        df["fail_reason_concepto"] = "FAIL_CONCEPTO_COLUMN_MISSING"
    else:
        c = concepto_series.astype("string")
        df["concepto_blank"] = c.isna() | (c.str.strip() == "")
        df["pass_concepto"] = ~df["concepto_blank"]
        df["fail_reason_concepto"] = ""
        df.loc[df["concepto_blank"], "fail_reason_concepto"] = "FAIL_CONCEPTO_BLANK"

    df["pass_all"] = df["pass_cd"] & df["pass_pu"] & df["pass_concepto"]


    return df
