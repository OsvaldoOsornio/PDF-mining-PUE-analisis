from __future__ import annotations

from pathlib import Path

import pytest

from pipeline_config import PipelineSettings, load_settings_from_toml


def test_load_settings_from_toml_reads_overrides(tmp_path: Path):
    cfg = tmp_path / "demo.toml"
    cfg.write_text(
        """
[paths]
base_dir = "."
data_dir = "runtime_data"

[pipeline]
mode = "scan"
partida_trigger = "ANALISIS: ([0-9.]+)"
profile_name = "PUE_SECTION_BOX_V1"

[stages]
run_stage_1 = true
run_stage_2 = true
run_stage_2_1 = false
run_stage_2_1_tokens = true
run_stage_3 = false
run_stage_3_tokens = true
run_stage_4 = true

[outputs]
output_filename = "demo.xlsx"
drop_columns = ["delta_cd"]
""".strip(),
        encoding="utf-8",
    )

    settings = load_settings_from_toml(cfg)

    assert settings.mode == "scan"
    assert settings.output_filename == "demo.xlsx"
    assert settings.data_dir == (tmp_path / "runtime_data").resolve()
    assert settings.run_stage_1 is True
    assert settings.run_stage_2_1_tokens is True
    assert settings.drop_columns == ("delta_cd",)


def test_validate_rejects_dual_grouping_modes(tmp_path: Path):
    settings = PipelineSettings(
        base_dir=tmp_path,
        data_dir=tmp_path / "data",
        run_stage_2_1=True,
        run_stage_2_1_tokens=True,
    )

    with pytest.raises(ValueError, match="Only one grouping mode"):
        settings.validate()
