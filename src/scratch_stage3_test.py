from pathlib import Path
from stage3.runner import batch_parse_apu_tokens

df = batch_parse_apu_tokens(
    profile_name="PUE_SECTION_BOX_V1",
    out_dir=Path("data/stage3_debug"),
)

print(df.head())
