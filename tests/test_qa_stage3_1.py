import pandas as pd

from stage3.qa_stage3_1 import apply_stage3_1_qa


def test_pass_all_requires_non_blank_concepto():
    df = pd.DataFrame(
        [
            {
                "apu_key": "70.01",
                "source_file": "APU_70.01.tokens.json",
                "costo_directo": 100.0,
                "precio_unitario": 120.0,
                "materiales": 60.0,
                "mano_obra": 40.0,
                "concepto": " ",  # blank on purpose
            },
            {
                "apu_key": "70.02",
                "source_file": "APU_70.02.tokens.json",
                "costo_directo": 100.0,
                "precio_unitario": 120.0,
                "materiales": 60.0,
                "mano_obra": 40.0,
                "concepto": "Trazo y nivelacion",
            },
        ]
    )

    out = apply_stage3_1_qa(df, component_cols=["materiales", "mano_obra"], print_summary=False)

    assert bool(out.loc[0, "pass_cd"]) is True
    assert bool(out.loc[0, "pass_pu"]) is True
    assert bool(out.loc[0, "pass_concepto"]) is False
    assert bool(out.loc[0, "pass_all"]) is False

    assert bool(out.loc[1, "pass_all"]) is True
