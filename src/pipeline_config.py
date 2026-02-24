from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import tomllib
from typing import Any


DEFAULT_DROP_COLUMNS = (
    "delta_cd",
    "delta_cd_pct",
    "fail_reason_pu",
    "delta_pu",
    "delta_pu_pct",
    "concepto_preview",
)

DEFAULT_PARTIDA_TRIGGER = r"AN[A\u00c1]LISIS\s*[:\-]?\s*([0-9.]+(?:[.-][0-9]+)*)"


@dataclass(frozen=True)
class PipelineSettings:
    base_dir: Path
    data_dir: Path
    mode: str = "digital"  # digital | scan

    run_stage_1: bool = False
    run_stage_2: bool = True
    run_stage_2_1: bool = False
    run_stage_2_1_tokens: bool = True
    run_stage_3: bool = False
    run_stage_3_tokens: bool = True
    run_stage_4: bool = True

    partida_trigger: str = DEFAULT_PARTIDA_TRIGGER
    profile_name: str = "PUE_SECTION_BOX_V1"

    stage2_1_y_top_cutoff: float | None = None
    stage2_1_y_bottom_cutoff: float | None = None
    stage3_y_top_cutoff: float | None = None
    stage3_y_bottom_cutoff: float | None = None

    output_filename: str = "apu_resumen.xlsx"
    drop_columns: tuple[str, ...] = field(default_factory=lambda: DEFAULT_DROP_COLUMNS)

    @property
    def input_raw_pdfs_dir(self) -> Path:
        return self.data_dir / "input_raw_pdfs"

    @property
    def stage1_preprocessed_dir(self) -> Path:
        return self.data_dir / "stage1_preprocessed"

    @property
    def stage2_ocr_txt_dir(self) -> Path:
        return self.data_dir / "stage2_ocr_txt"

    @property
    def stage2_1_grouped_dir(self) -> Path:
        return self.data_dir / "stage2_1_grouped"

    @property
    def stage3_boxes_dir(self) -> Path:
        return self.data_dir / "stage3_boxes"

    @property
    def stage3_debug_dir(self) -> Path:
        return self.data_dir / "stage3_debug"

    @property
    def output_excel_dir(self) -> Path:
        return self.data_dir / "output_excel"

    def validate(self) -> PipelineSettings:
        mode = self.mode.lower().strip()
        if mode not in {"digital", "scan"}:
            raise ValueError(f"Invalid mode={self.mode!r}. Expected 'digital' or 'scan'.")

        if self.run_stage_2_1 and self.run_stage_2_1_tokens:
            raise ValueError("Only one grouping mode can be enabled: run_stage_2_1 or run_stage_2_1_tokens.")

        if self.run_stage_3 and self.run_stage_3_tokens:
            raise ValueError("Only one parsing mode can be enabled: run_stage_3 or run_stage_3_tokens.")

        if not self.partida_trigger.strip():
            raise ValueError("partida_trigger cannot be blank.")

        return self


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _resolve_path(raw_path: str | Path, *, anchor: Path) -> Path:
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate
    return (anchor / candidate).resolve()


def _opt_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    return float(value)


def default_settings(base_dir: Path | None = None) -> PipelineSettings:
    root = (base_dir or _project_root()).resolve()
    return PipelineSettings(base_dir=root, data_dir=root / "data").validate()


def load_settings_from_toml(config_path: str | Path, base_dir: Path | None = None) -> PipelineSettings:
    cfg_path = Path(config_path).resolve()
    raw = tomllib.loads(cfg_path.read_text(encoding="utf-8"))

    pipeline_cfg = raw.get("pipeline", {})
    stages_cfg = raw.get("stages", {})
    cutoffs_cfg = raw.get("cutoffs", {})
    outputs_cfg = raw.get("outputs", {})
    paths_cfg = raw.get("paths", {})

    default_root = (base_dir or _project_root()).resolve()
    cfg_anchor = cfg_path.parent

    raw_base_dir = paths_cfg.get("base_dir")
    if raw_base_dir is None:
        resolved_base_dir = default_root
    else:
        resolved_base_dir = _resolve_path(raw_base_dir, anchor=cfg_anchor)

    raw_data_dir = paths_cfg.get("data_dir", "data")
    resolved_data_dir = _resolve_path(raw_data_dir, anchor=resolved_base_dir)

    drop_columns = outputs_cfg.get("drop_columns", list(DEFAULT_DROP_COLUMNS))
    if not isinstance(drop_columns, list):
        raise ValueError("outputs.drop_columns must be a list of strings.")

    settings = PipelineSettings(
        base_dir=resolved_base_dir,
        data_dir=resolved_data_dir,
        mode=str(pipeline_cfg.get("mode", "digital")),
        run_stage_1=bool(stages_cfg.get("run_stage_1", False)),
        run_stage_2=bool(stages_cfg.get("run_stage_2", True)),
        run_stage_2_1=bool(stages_cfg.get("run_stage_2_1", False)),
        run_stage_2_1_tokens=bool(stages_cfg.get("run_stage_2_1_tokens", True)),
        run_stage_3=bool(stages_cfg.get("run_stage_3", False)),
        run_stage_3_tokens=bool(stages_cfg.get("run_stage_3_tokens", True)),
        run_stage_4=bool(stages_cfg.get("run_stage_4", True)),
        partida_trigger=str(pipeline_cfg.get("partida_trigger", DEFAULT_PARTIDA_TRIGGER)),
        profile_name=str(pipeline_cfg.get("profile_name", "PUE_SECTION_BOX_V1")),
        stage2_1_y_top_cutoff=_opt_float(cutoffs_cfg.get("stage2_1_y_top_cutoff")),
        stage2_1_y_bottom_cutoff=_opt_float(cutoffs_cfg.get("stage2_1_y_bottom_cutoff")),
        stage3_y_top_cutoff=_opt_float(cutoffs_cfg.get("stage3_y_top_cutoff")),
        stage3_y_bottom_cutoff=_opt_float(cutoffs_cfg.get("stage3_y_bottom_cutoff")),
        output_filename=str(outputs_cfg.get("output_filename", "apu_resumen.xlsx")),
        drop_columns=tuple(str(c) for c in drop_columns),
    )
    return settings.validate()


# Backward-compatible defaults for legacy imports.
DEFAULT_SETTINGS = default_settings()
BASE_DIR = DEFAULT_SETTINGS.base_dir
MODE = DEFAULT_SETTINGS.mode
RUN_STAGE_1 = DEFAULT_SETTINGS.run_stage_1
RUN_STAGE_2 = DEFAULT_SETTINGS.run_stage_2
RUN_STAGE_2_1 = DEFAULT_SETTINGS.run_stage_2_1
RUN_STAGE_2_1_TOKENS = DEFAULT_SETTINGS.run_stage_2_1_tokens
RUN_STAGE_3 = DEFAULT_SETTINGS.run_stage_3
RUN_STAGE_3_TOKENS = DEFAULT_SETTINGS.run_stage_3_tokens
RUN_STAGE_4 = DEFAULT_SETTINGS.run_stage_4
PARTIDA_TRIGGER = DEFAULT_SETTINGS.partida_trigger
PROFILE_NAME = DEFAULT_SETTINGS.profile_name
STAGE2_1_Y_TOP_CUTOFF = DEFAULT_SETTINGS.stage2_1_y_top_cutoff
STAGE2_1_Y_BOTTOM_CUTOFF = DEFAULT_SETTINGS.stage2_1_y_bottom_cutoff
STAGE3_Y_TOP_CUTOFF = DEFAULT_SETTINGS.stage3_y_top_cutoff
STAGE3_Y_BOTTOM_CUTOFF = DEFAULT_SETTINGS.stage3_y_bottom_cutoff
OUTPUT_FILENAME = DEFAULT_SETTINGS.output_filename
DROP_COLUMNS = DEFAULT_SETTINGS.drop_columns

