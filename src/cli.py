from __future__ import annotations

import argparse
from pathlib import Path
import sys

try:
    from .pipeline import clean_pipeline_artifacts, run_full_pipeline
    from .pipeline_config import default_settings, load_settings_from_toml
    from .preflight import load_settings_for_preflight, print_preflight_report, run_preflight
    from .synthetic_demo import generate_synthetic_demo_pdf
except ImportError:
    from pipeline import clean_pipeline_artifacts, run_full_pipeline
    from pipeline_config import default_settings, load_settings_from_toml
    from preflight import load_settings_for_preflight, print_preflight_report, run_preflight
    from synthetic_demo import generate_synthetic_demo_pdf


def _resolve_settings(config_path: str | None, default_config: str) -> object:
    if config_path is None:
        cfg_path = Path(default_config)
    else:
        cfg_path = Path(config_path)

    if cfg_path.exists():
        return load_settings_from_toml(cfg_path)

    if config_path is None and not cfg_path.exists():
        return default_settings()

    raise FileNotFoundError(f"Config file not found: {cfg_path}")


def _cmd_run(args: argparse.Namespace) -> int:
    settings = _resolve_settings(args.config, "configs/default.toml")
    if args.clean:
        clean_pipeline_artifacts(settings, clean_input_raw_pdfs=args.clean_input)
    run_full_pipeline(settings)
    return 0


def _cmd_preflight(args: argparse.Namespace) -> int:
    settings = load_settings_for_preflight(args.config)
    report = run_preflight(settings)
    print_preflight_report(report)
    return 0 if report.ok else 1


def _cmd_demo(args: argparse.Namespace) -> int:
    settings = _resolve_settings(args.config, "configs/demo_scan.toml")

    if args.clean:
        clean_pipeline_artifacts(settings, clean_input_raw_pdfs=True)

    if not args.skip_preflight:
        report = run_preflight(settings)
        print_preflight_report(report)
        if not report.ok:
            return 1

    demo_pdf = generate_synthetic_demo_pdf(
        settings.input_raw_pdfs_dir,
        filename="synthetic_demo_apu.pdf",
        clean_existing=True,
    )
    print(f"[Demo] Synthetic PDF generated at: {demo_pdf}")

    run_full_pipeline(settings)
    print(f"[Demo] Completed. Excel output: {settings.output_excel_dir / settings.output_filename}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="PUE PDF-to-Excel pipeline CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="Run the configured pipeline")
    run_parser.add_argument("--config", type=str, default="configs/default.toml", help="Path to TOML config")
    run_parser.add_argument("--clean", action="store_true", help="Clean generated stage outputs before running")
    run_parser.add_argument(
        "--clean-input",
        action="store_true",
        help="Also clean data/input_raw_pdfs (useful for demo resets)",
    )
    run_parser.set_defaults(handler=_cmd_run)

    preflight_parser = sub.add_parser("preflight", help="Validate runtime prerequisites")
    preflight_parser.add_argument("--config", type=str, default="configs/default.toml", help="Path to TOML config")
    preflight_parser.set_defaults(handler=_cmd_preflight)

    demo_parser = sub.add_parser("demo", help="Generate synthetic data and run a full demo")
    demo_parser.add_argument("--config", type=str, default="configs/demo_scan.toml", help="Path to TOML config")
    demo_parser.add_argument("--clean", action="store_true", help="Clean pipeline artifacts before demo run")
    demo_parser.add_argument("--skip-preflight", action="store_true", help="Skip preflight validation")
    demo_parser.set_defaults(handler=_cmd_demo)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.handler(args))


if __name__ == "__main__":
    sys.exit(main())

