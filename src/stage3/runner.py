from pathlib import Path
import pandas as pd
import json

from .profiles import PROFILE_REGISTRY  # must contain your profiles
from .concepto_parsers import extract_concepto_from_grouped_apu


# By default, Stage 3 will read the grouped APU files from Stage 2.1
# Use the project root (two levels up from this file) so paths point to
# the repository `data/` directory (e.g. C:\...\Pdf to Excel PUE\data\...)
BASE_DIR = Path(__file__).resolve().parents[2]
GROUPED_DIR = BASE_DIR / "data" / "stage2_1_grouped"
OCR_TXT_DIR = BASE_DIR / "data" / "stage2_ocr_txt"  # fallback if you ever need per-page



concepto_profile = PROFILE_REGISTRY.get("CONCEPTO_BOX_V1")
if concepto_profile is None:
    raise ValueError("Missing profile CONCEPTO_BOX_V1 in PROFILE_REGISTRY")



def batch_parse_apu_pages(
    
    profile_name: str,
    trigger_word: str | None = None,
    txt_dir: Path | None = None,
) -> pd.DataFrame:
    """
    Stage 3 main entry point.

    - profile_name: key in PROFILE_REGISTRY (e.g. "DE1_SUBTOTALES")
    - trigger_word: optional manual trigger for description, if the profile uses it
    - txt_dir: directory with .txt files to parse
               default = grouped APUs from Stage 2.1
    """
    if txt_dir is None:
        txt_dir = GROUPED_DIR

    if profile_name not in PROFILE_REGISTRY:
        raise ValueError(f"Unknown profile_name={profile_name!r}. "
                         f"Available: {list(PROFILE_REGISTRY.keys())}")

    profile = PROFILE_REGISTRY[profile_name]

    txt_files = sorted(txt_dir.glob("*.txt"))
    rows = []

    print(f"[Stage 3] Using profile: {profile_name}")
    print(f"[Stage 3] Reading TXT files from: {txt_dir}")
    print(f"[Stage 3] Found {len(txt_files)} TXT file(s)")

    for path in txt_files:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception as e:
            print(f"[Stage 3] ERROR reading {path.name}: {e}")
            continue

        # Each profile may implement `parse_apu(text, trigger_word=...)` or `parse(text)`.
        # Call whichever is available and handle both signatures gracefully.
        parser = getattr(profile, "parse_apu", None) or getattr(profile, "parse", None)
        if parser is None or not callable(parser):
            print(f"[Stage 3] ERROR: profile {profile_name!r} has no parse method")
            continue

        # Try calling with (text, trigger_word) first, then fallback to (text,)
        try:
            try:
                row = parser(text, trigger_word=trigger_word)
            except TypeError:
                # parser likely doesn't accept trigger_word
                row = parser(text)
        except Exception as e:
            print(f"[Stage 3] ERROR parsing {path.name} with profile {profile_name}: {e}")
            continue
        row["source_file"] = path.name
        rows.append(row)

    df = pd.DataFrame(rows)
    print(f"[Stage 3] Parsed {len(df)} row(s)")
    return df


def batch_parse_apu_tokens(
    profile_name: str,
    grouped_dir: Path | None = None,
    out_dir: Path | None = None,
    y_top_cutoff: float | None = None,
    y_bottom_cutoff: float | None = None,
) -> pd.DataFrame:
    """
    Stage 3 (token-based) entry point.

    Reads:  data/stage2_1_grouped/APU_*.tokens.json
    Writes: optional debug JSONs (boxes/values) if out_dir is provided
    Returns: DataFrame with section values per APU
    """

    from .section_boxes import extract_section_boxes_from_grouped_apu
    from .section_values import extract_values_from_boxes

    if grouped_dir is None:
        grouped_dir = GROUPED_DIR

    if profile_name not in PROFILE_REGISTRY:
        raise ValueError(f"Unknown profile_name={profile_name!r}. "
                         f"Available: {list(PROFILE_REGISTRY.keys())}")

    profile = PROFILE_REGISTRY[profile_name]

    tok_files = sorted(grouped_dir.glob("APU_*.tokens.json"))
    print(f"[Stage 3/Tokens] Using profile: {profile_name}")
    print(f"[Stage 3/Tokens] Reading token-grouped files from: {grouped_dir}")
    print(f"[Stage 3/Tokens] Found {len(tok_files)} file(s)")

    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    for path in tok_files:
        try:
            grouped = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[Stage 3/Tokens] ERROR reading {path.name}: {e}")
            continue

        try:
            boxes = extract_section_boxes_from_grouped_apu(
                grouped_apu=grouped,
                profile=profile,
                y_top_cutoff=y_top_cutoff,
                y_bottom_cutoff=y_bottom_cutoff,
            )
            values = extract_values_from_boxes(grouped_apu=grouped, boxes_out=boxes)

            row = {"apu_key": values.get("apu_key"), "source_file": path.name}

            # NEW header fields
            row["costo_directo"] = values.get("costo_directo")
            row["precio_unitario"] = values.get("precio_unitario")

            # Existing section fields
            for sec_name, sec in (values.get("sections", {}) or {}).items():
                row[sec_name] = sec.get("value")


            # Concepto (after row exists)
            concepto, concepto_trace = extract_concepto_from_grouped_apu(
                grouped_apu=grouped,
                profile=concepto_profile,
            )
            row["concepto"] = concepto
            row["concepto_preview"] = (concepto_trace or {}).get("preview")

            rows.append(row)

        except Exception as e:
            print(f"[Stage 3/Tokens] ERROR parsing {path.name}: {e}")
            continue

        if out_dir is not None:
            (out_dir / (path.stem + ".boxes.json")).write_text(
                json.dumps(boxes, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            (out_dir / (path.stem + ".values.json")).write_text(
                json.dumps(values, ensure_ascii=False, indent=2), encoding="utf-8"
            )


    df = pd.DataFrame(rows)
    print(f"[Stage 3/Tokens] Parsed {len(df)} row(s)")
    return df


if __name__ == "__main__":
    # Minimal CLI for debugging / running this module directly.
    import argparse

    parser = argparse.ArgumentParser(description="Run Stage 3 token parser (debug)")
    parser.add_argument("--profile", default="PUE_SECTION_BOX_V1", help="profile name (key in PROFILE_REGISTRY)")
    parser.add_argument("--grouped-dir", default=None, help="path to grouped tokens dir (overrides default)")
    parser.add_argument("--out-dir", default="data/stage3_debug", help="output debug dir")
    parser.add_argument("--y-top-cutoff", type=float, default=None)
    parser.add_argument("--y-bottom-cutoff", type=float, default=None)
    args = parser.parse_args()

    gd = Path(args.grouped_dir) if args.grouped_dir else None
    out = Path(args.out_dir) if args.out_dir else None
    df = batch_parse_apu_tokens(
        profile_name=args.profile,
        grouped_dir=gd,
        out_dir=out,
        y_top_cutoff=args.y_top_cutoff,
        y_bottom_cutoff=args.y_bottom_cutoff,
    )
    print(f"Finished. Parsed {len(df)} rows.\nColumns: {list(df.columns)}")


