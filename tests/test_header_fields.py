import re

from stage3.header_fields import extract_field_by_anchor


def test_extract_field_by_anchor_chooses_rightmost_numeric_token():
    page_lines = [
        {
            "text": "COSTO DIRECTO 1,200.00 1,250.00 100%",
            "text_norm": "COSTO DIRECTO 1,200.00 1,250.00 100%",
            "tokens": [
                {"text": "COSTO", "x0": 10, "x1": 40, "y0": 100, "y1": 110},
                {"text": "DIRECTO", "x0": 45, "x1": 90, "y0": 100, "y1": 110},
                {"text": "1,200.00", "x0": 120, "x1": 170, "y0": 100, "y1": 110},
                {"text": "1,250.00", "x0": 220, "x1": 270, "y0": 100, "y1": 110},
                {"text": "100%", "x0": 300, "x1": 330, "y0": 100, "y1": 110},
            ],
        }
    ]

    value, trace = extract_field_by_anchor(
        page_lines=page_lines,
        anchor_rx=re.compile(r"\bCOSTO\s+DIRECTO\b", re.IGNORECASE),
        lookahead_lines=0,
    )

    assert value == 1250.0
    assert trace["selector"] == "rightmost_number"
