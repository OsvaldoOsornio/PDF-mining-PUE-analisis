# %% [markdown]
# # Stage 4 – Export parsed APU data to Excel

# %% [markdown]
# ## Cell 1 – Imports & paths

# %%
from pathlib import Path
import pandas as pd

BASE_DIR = Path(".").resolve()
OUTPUT_DIR = BASE_DIR / "data" / "output_excel"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# %% [markdown]
# ## Cell 2 – Export function (Improved version with autofit)

# %%
def export_apu_dataframe_to_excel(df: pd.DataFrame, filename: str = "apu_resumen.xlsx") -> Path:
    """
    Export the parsed APU DataFrame to Excel with auto-sized columns.
    """
    out_path = OUTPUT_DIR / filename

    if df is None or df.empty:
        print("❌ ERROR: DataFrame is empty or None. Stage 3 may have failed.")
        return out_path

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="APUs")

        # Auto-fit column widths
        ws = writer.sheets["APUs"]
        for col_cells in ws.columns:
            max_len = 0
            col_header = col_cells[0].value or ""
            max_len = max(max_len, len(str(col_header)))

            for cell in col_cells[1:]:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))

            ws.column_dimensions[col_cells[0].column_letter].width = min(max_len + 2, 60)

    print(f"✅ Excel exported to: {out_path}")
    return out_path
