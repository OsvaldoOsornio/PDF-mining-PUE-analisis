from pathlib import Path
import sys
import json

BASE_DIR = Path(__file__).resolve().parent.parent.parent
SRC_DIR = BASE_DIR / "src"
sys.path.append(str(SRC_DIR))

GROUPED_DIR = BASE_DIR / "data" / "stage2_1_grouped"
OUT_DIR = BASE_DIR / "data" / "stage3_boxes"
OUT_DIR.mkdir(parents=True, exist_ok=True)



from stage3.section_boxes import extract_section_boxes_from_grouped_apu
from stage3.profiles import PUE_SECTION_BOX_PROFILE
from stage3.section_values import extract_values_from_boxes



def print_spans(out: dict):
    sections = out.get("sections", {})
    for sec_name, sec in sections.items():
        for s in sec.get("spans", []):
            print(
                f"[{sec_name}] page={s['page_index']} "
                f"y0={s['y0']:.2f} y1={s['y1']:.2f} "
                f"x0={s['x0']:.2f} x1={s['x1']:.2f} "
                f"trigger='{s['trigger_text']}'"
            )



def run_one(file_name: str):
    p = GROUPED_DIR / file_name
    grouped = json.loads(p.read_text(encoding="utf-8"))
    
    # 1) Boxes
    out_boxes = extract_section_boxes_from_grouped_apu(
        grouped_apu=grouped,
        profile=PUE_SECTION_BOX_PROFILE,
        y_top_cutoff=None,
        y_bottom_cutoff=None,
    )
    
    # 2) Values (uses boxes)
    out_vals = extract_values_from_boxes(
        grouped_apu=grouped, 
        boxes_out=out_boxes
    )

    # 3) Write output
    out_path = OUT_DIR / (p.stem + ".values.json")
    out_path.write_text(json.dumps(out_vals, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote: {out_path}")

    # Optional: print spans for quick QA
    print_spans(out_boxes)



if __name__ == "__main__":
    # Replace with a real grouped file name you want to test:
    run_one("APU_72.04.tokens.json")
    
