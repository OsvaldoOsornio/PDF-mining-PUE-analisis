from stage3.concepto_parsers import extract_concepto_from_grouped_apu


def _token(text, x0, y0, w=20, h=10):
    return {
        "text": text,
        "x0": x0,
        "x1": x0 + w,
        "y0": y0,
        "y1": y0 + h,
        "w": w,
        "h": h,
    }


def test_extract_concepto_with_y_min_even_without_anchor():
    grouped_apu = {
        "apu_key": "70.01",
        "pages": [
            {
                "page_index": 1,
                "tokens": [
                    _token("TRABAJOS", 100, 200),
                    _token("PRELIMINARES", 180, 200),
                    _token("EN", 100, 220),
                    _token("ZONA", 130, 220),
                    _token("MATERIALES", 100, 260),  # stop marker
                ],
            }
        ],
    }
    profile = {
        "anchor": r"\bCONCEPTO\b",
        "stop_words": ["MATERIALES"],
        "y_min": 190,
        "y_tol_mult": 0.4,
        "max_pages": 2,
    }

    text, trace = extract_concepto_from_grouped_apu(grouped_apu, profile)

    assert trace["found"] is True
    assert "TRABAJOS PRELIMINARES" in text
    assert "MATERIALES" not in text


def test_extract_concepto_without_anchor_and_without_y_min_is_safe():
    grouped_apu = {"apu_key": "71.01", "pages": [{"page_index": 1, "tokens": [_token("OTRO", 100, 200)]}]}
    profile = {"anchor": r"\bCONCEPTO\b", "y_tol_mult": 0.4}

    text, trace = extract_concepto_from_grouped_apu(grouped_apu, profile)

    assert text == ""
    assert trace["found"] is False
