from __future__ import annotations

from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from stage3.runner import batch_parse_apu_tokens  # noqa: E402


def main() -> None:
    df = batch_parse_apu_tokens(
        profile_name="PUE_SECTION_BOX_V1",
        out_dir=ROOT / "data" / "stage3_debug",
    )
    print(df.head())


if __name__ == "__main__":
    main()

