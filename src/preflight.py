from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess
import sys
from typing import Iterable

try:
    from .pipeline_config import PipelineSettings, default_settings, load_settings_from_toml
except ImportError:
    from pipeline_config import PipelineSettings, default_settings, load_settings_from_toml


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    detail: str


@dataclass(frozen=True)
class PreflightReport:
    checks: tuple[CheckResult, ...]

    @property
    def ok(self) -> bool:
        return all(check.ok for check in self.checks)


def _run_command(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, capture_output=True, text=True, check=False)


def check_python_version(min_version: tuple[int, int] = (3, 11)) -> CheckResult:
    current = sys.version_info
    ok = (current.major, current.minor) >= min_version
    detail = f"Detected Python {current.major}.{current.minor}.{current.micro}; required >= {min_version[0]}.{min_version[1]}"
    return CheckResult(name="python_version", ok=ok, detail=detail)


def check_tesseract_available() -> CheckResult:
    try:
        proc = _run_command(["tesseract", "--version"])
    except FileNotFoundError:
        return CheckResult("tesseract_binary", False, "Command 'tesseract' not found in PATH.")
    except Exception as exc:  # pragma: no cover - defensive branch
        return CheckResult("tesseract_binary", False, f"Unexpected error running tesseract: {exc}")

    if proc.returncode != 0:
        return CheckResult("tesseract_binary", False, proc.stderr.strip() or "tesseract command failed.")

    first_line = (proc.stdout or "").splitlines()
    detail = first_line[0] if first_line else "tesseract command succeeded."
    return CheckResult("tesseract_binary", True, detail)


def detect_tesseract_languages() -> tuple[set[str], str]:
    try:
        proc = _run_command(["tesseract", "--list-langs"])
    except FileNotFoundError:
        return set(), "Command 'tesseract' not found in PATH."
    except Exception as exc:  # pragma: no cover - defensive branch
        return set(), f"Unexpected error running tesseract --list-langs: {exc}"

    if proc.returncode != 0:
        return set(), proc.stderr.strip() or "Could not list tesseract languages."

    langs = set()
    for line in (proc.stdout or "").splitlines():
        item = line.strip()
        if not item or item.lower().startswith("list of available languages"):
            continue
        langs.add(item)
    return langs, f"Detected languages: {', '.join(sorted(langs))}" if langs else "No tesseract languages detected."


def check_tesseract_languages(required_languages: Iterable[str]) -> CheckResult:
    detected, detail = detect_tesseract_languages()
    required = {lang.strip() for lang in required_languages if lang.strip()}
    missing = sorted(required - detected)

    if missing:
        return CheckResult(
            name="tesseract_languages",
            ok=False,
            detail=f"{detail}. Missing required languages: {', '.join(missing)}",
        )
    return CheckResult(name="tesseract_languages", ok=True, detail=detail)


def ensure_directory(path: Path) -> CheckResult:
    try:
        path.mkdir(parents=True, exist_ok=True)
    except Exception as exc:
        return CheckResult(f"dir:{path}", False, f"Could not create directory: {exc}")
    return CheckResult(f"dir:{path}", True, "Directory is available.")


def run_preflight(
    settings: PipelineSettings | None = None,
    *,
    required_languages: tuple[str, ...] = ("spa", "eng"),
) -> PreflightReport:
    cfg = (settings or default_settings()).validate()

    checks: list[CheckResult] = [check_python_version()]

    tesseract_check = check_tesseract_available()
    checks.append(tesseract_check)
    if tesseract_check.ok:
        checks.append(check_tesseract_languages(required_languages))
    else:
        checks.append(
            CheckResult(
                "tesseract_languages",
                False,
                "Skipped language check because tesseract binary is unavailable.",
            )
        )

    checks.extend(
        [
            ensure_directory(cfg.data_dir),
            ensure_directory(cfg.input_raw_pdfs_dir),
            ensure_directory(cfg.stage1_preprocessed_dir),
            ensure_directory(cfg.stage2_ocr_txt_dir),
            ensure_directory(cfg.stage2_1_grouped_dir),
            ensure_directory(cfg.stage3_boxes_dir),
            ensure_directory(cfg.output_excel_dir),
        ]
    )
    return PreflightReport(tuple(checks))


def print_preflight_report(report: PreflightReport) -> None:
    status = "PASS" if report.ok else "FAIL"
    print(f"[Preflight] Overall: {status}")
    for check in report.checks:
        marker = "OK" if check.ok else "FAIL"
        print(f"[Preflight] {marker} {check.name}: {check.detail}")


def load_settings_for_preflight(config_path: str | Path | None) -> PipelineSettings:
    if config_path is None:
        return default_settings()
    return load_settings_from_toml(config_path)

