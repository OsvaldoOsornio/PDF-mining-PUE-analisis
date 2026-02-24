from __future__ import annotations

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.synthetic_demo import generate_synthetic_demo_pdf  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate synthetic PDF(s) for portfolio demo")
    parser.add_argument("--output-dir", default="data/input_raw_pdfs", help="Destination folder for generated PDF")
    parser.add_argument("--filename", default="synthetic_demo_apu.pdf", help="Output PDF name")
    parser.add_argument("--no-clean", action="store_true", help="Do not remove previous synthetic demo PDFs")
    args = parser.parse_args()

    output_dir = (ROOT / args.output_dir).resolve() if not Path(args.output_dir).is_absolute() else Path(args.output_dir)
    pdf_path = generate_synthetic_demo_pdf(
        output_dir=output_dir,
        filename=args.filename,
        clean_existing=not args.no_clean,
    )
    print(f"Synthetic demo PDF generated: {pdf_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

