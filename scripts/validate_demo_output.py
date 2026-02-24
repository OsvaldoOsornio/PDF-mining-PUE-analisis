from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parent.parent


def _to_float(value) -> float:
    if pd.isna(value):
        raise ValueError("Value is NaN.")
    text = str(value).replace("$", "").replace(",", "").strip()
    return float(text)


def _normalize_apu_key(value) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    if text.endswith(".0"):
        return text[:-2]
    return text


def validate_output(expected_path: Path, excel_path: Path) -> None:
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    tol = float(expected.get("tolerance", 0.01))
    expected_rows = expected.get("rows", [])

    if not excel_path.exists():
        raise FileNotFoundError(f"Expected output file not found: {excel_path}")

    df = pd.read_excel(excel_path)
    if df.empty:
        raise AssertionError("Output Excel is empty.")

    if "apu_key" not in df.columns:
        raise AssertionError("Output Excel is missing required column 'apu_key'.")

    df = df.copy()
    df["__apu_key_norm__"] = df["apu_key"].map(_normalize_apu_key)

    required_columns = {"materiales", "mano_obra", "costo_directo", "precio_unitario", "pass_all", "concepto"}
    missing_cols = required_columns - set(df.columns)
    if missing_cols:
        raise AssertionError(f"Output Excel is missing columns: {sorted(missing_cols)}")

    for row in expected_rows:
        apu_key = row["apu_key"]
        found = df.loc[df["__apu_key_norm__"] == apu_key]
        if found.empty:
            raise AssertionError(f"APU key not found in output: {apu_key}")

        actual = found.iloc[0]
        for numeric_field in ("materiales", "mano_obra", "costo_directo", "precio_unitario"):
            actual_value = _to_float(actual[numeric_field])
            expected_value = float(row[numeric_field])
            delta = abs(actual_value - expected_value)
            if delta > tol:
                raise AssertionError(
                    f"{apu_key} field '{numeric_field}' mismatch. expected={expected_value} actual={actual_value} delta={delta}"
                )

        expected_pass_all = bool(row.get("pass_all", True))
        actual_pass_all = bool(actual["pass_all"])
        if actual_pass_all != expected_pass_all:
            raise AssertionError(f"{apu_key} field 'pass_all' mismatch. expected={expected_pass_all} actual={actual_pass_all}")

        concepto = str(actual.get("concepto", "")).strip()
        if not concepto:
            raise AssertionError(f"{apu_key} has blank 'concepto'.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate synthetic demo output Excel against expected values")
    parser.add_argument("--expected", default="examples/synthetic_demo/expected_values.json", help="Expected values JSON path")
    parser.add_argument("--excel", default="data/output_excel/apu_resumen.xlsx", help="Generated Excel path")
    args = parser.parse_args()

    expected_path = (ROOT / args.expected).resolve() if not Path(args.expected).is_absolute() else Path(args.expected)
    excel_path = (ROOT / args.excel).resolve() if not Path(args.excel).is_absolute() else Path(args.excel)

    try:
        validate_output(expected_path, excel_path)
    except Exception as exc:
        print(f"Validation failed: {exc}")
        return 1

    print(f"Validation passed for output file: {excel_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

