from __future__ import annotations

from pathlib import Path
import subprocess

from pipeline_config import PipelineSettings
import preflight


def _proc(returncode: int, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args=["x"], returncode=returncode, stdout=stdout, stderr=stderr)


def test_run_preflight_success(monkeypatch, tmp_path: Path):
    def fake_run(args: list[str]):
        if args == ["tesseract", "--version"]:
            return _proc(0, stdout="tesseract 5.5.0\n")
        if args == ["tesseract", "--list-langs"]:
            return _proc(0, stdout="List of available languages in C:\\tessdata\neng\nspa\n")
        raise AssertionError(f"Unexpected command: {args}")

    monkeypatch.setattr(preflight, "_run_command", fake_run)

    settings = PipelineSettings(base_dir=tmp_path, data_dir=tmp_path / "data", mode="scan").validate()
    report = preflight.run_preflight(settings)

    assert report.ok is True
    assert any(check.name == "tesseract_languages" and check.ok for check in report.checks)
    assert settings.output_excel_dir.exists()


def test_run_preflight_fails_when_spanish_language_missing(monkeypatch, tmp_path: Path):
    def fake_run(args: list[str]):
        if args == ["tesseract", "--version"]:
            return _proc(0, stdout="tesseract 5.5.0\n")
        if args == ["tesseract", "--list-langs"]:
            return _proc(0, stdout="List of available languages in C:\\tessdata\neng\n")
        raise AssertionError(f"Unexpected command: {args}")

    monkeypatch.setattr(preflight, "_run_command", fake_run)

    settings = PipelineSettings(base_dir=tmp_path, data_dir=tmp_path / "data").validate()
    report = preflight.run_preflight(settings)

    assert report.ok is False
    lang_check = [check for check in report.checks if check.name == "tesseract_languages"][0]
    assert lang_check.ok is False
    assert "spa" in lang_check.detail
