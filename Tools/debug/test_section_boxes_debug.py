from __future__ import annotations

from pathlib import Path
import json
import sys


ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from stage3.profiles import PUE_SECTION_BOX_PROFILE  # noqa: E402
from stage3.section_boxes import extract_section_boxes_from_grouped_apu  # noqa: E402
from stage3.section_values import extract_values_from_boxes  # noqa: E402


GROUPED_DIR = ROOT / "data" / "stage2_1_grouped"
OUT_DIR = ROOT / "data" / "stage3_boxes"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def print_spans(out: dict) -> None:
    sections = out.get("sections", {})
    for sec_name, sec in sections.items():
        for span in sec.get("spans", []):
            print(
                f"[{sec_name}] page={span['page_index']} "
                f"y0={span['y0']:.2f} y1={span['y1']:.2f} "
                f"x0={span['x0']:.2f} x1={span['x1']:.2f} "
                f"trigger='{span['trigger_text']}'"
            )


def run_one(file_name: str) -> Path:
    grouped_path = GROUPED_DIR / file_name
    grouped = json.loads(grouped_path.read_text(encoding="utf-8"))

    out_boxes = extract_section_boxes_from_grouped_apu(
        grouped_apu=grouped,
        profile=PUE_SECTION_BOX_PROFILE,
        y_top_cutoff=None,
        y_bottom_cutoff=None,
    )
    out_values = extract_values_from_boxes(grouped_apu=grouped, boxes_out=out_boxes)

    out_path = OUT_DIR / (grouped_path.stem + ".values.json")
    out_path.write_text(json.dumps(out_values, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote: {out_path}")
    print_spans(out_boxes)
    return out_path


if __name__ == "__main__":
    run_one("APU_72.04.tokens.json")

