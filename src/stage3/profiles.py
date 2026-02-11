# src/stage3/profiles.py

PERFIL_ANEXO7_VERTICAL = {
    "descripcion": {
        "strategy": "vertical",
        "trigger": "DESCRIPCIÓN",
    },
    "headers": {
        "partida_regex": r"Partida\s*:\s*([0-9\-\.]+)",
        "unidad_regex": r"Unidad\s*:\s*([A-ZÁÉÍÓÚ\.]+)",
    },
    "subtotales": {
        "strategy": "inline",
    },
    "totals": {
        "use": True,
    },
}

PERFIL_SUMAS_BLOCKS = {
    # No descripcion needed for this format
    "descripcion": {
        "strategy": "none",
        "trigger": "",
    },
    "headers": {
        "partida_regex": r"Partida\s+No\.\s*([0-9.]+)",
        "unidad_regex": r"Unidad\s+de\s+Medida\s*:\s*([A-Z0-9]+)",
    },
    "subtotales": {
        "strategy": "blocks",
    },
    "totals": {
        "use": True,
    },
}

# src/stage3/profiles.py

from .subtotal_parsers import extract_subtotals_de1
from .header_parsers import extract_partida, extract_contrato, extract_unidad
from .helpers_common import extract_totals_block


class Profile_DE1_Subtotales:
    """
    DE-1 profile: ignores description entirely.
    Extracts 4 subtotal families + CD + PU.
    """

    name = "DE1_SUBTOTALES"

    def parse(self, text: str):
        contrato = extract_contrato(text)
        partida = extract_partida(text)
        unidad = extract_unidad(text)

        # This format does not use description
        descripcion = ""

        # Subtotals (materiales / MO / equipo+herramienta / básicos)
        subtotals = extract_subtotals_de1(text)

        # Totals, with per-profile lookahead
        totals = extract_totals_block(
            text,
            lookahead={
                "costo_directo": 2,
                "indirectos": 2,
                "financiamiento": 2,
                "utilidad": 2,
                "precio_unitario": 2,
            },
        )

        return {
            "contrato": contrato,
            "partida": partida,
            "unidad": unidad,
            "descripcion": descripcion,
            "materiales": subtotals.get("subtotal_materiales"),
            "mano_obra": subtotals.get("subtotal_mano_obra"),
            "equipo_herramienta": subtotals.get("subtotal_equipo_herramienta"),
            "basicos": subtotals.get("subtotal_basicos"),
            "costo_directo": totals.get("costo_directo"),
            "indirectos": totals.get("indirectos"),
            "financiamiento": totals.get("financiamiento"),
            "utilidad": totals.get("utilidad"),
            "precio_unitario": totals.get("precio_unitario"),
        }


PUE_SECTION_BOX_PROFILE = {
    "name": "PUE_SECTION_BOX_V1",
    "y_tol_mult": 0.4,
    "stop_all": r"\bCOSTO\s+DIRECTO\b",
    "section_map": {
        "materiales": [r"\bMATERIALES\b"],
        "mano_obra": [r"\bMANO\s+DE\s+OBRA\b"],
        "equipo_herramienta": [r"\bHERRAMIENTAS\b", r"\bEQUIPO\s+Y\s+HERRAMIENTA\b"],
        "equipo_menor": [r"\bEQUIPO\s+MENOR\b"],
        "subcontratacion": [r"\bSUBCONTRATACI[ÓO]N\b"],
        "auxiliares": [r"\bAUXILIARES\b"],
        "basicos": [r"\bB[ÁA]SICOS\b", r"\bBASICOS\b"],
    },
}

CONCEPTO_BOX_PROFILE = {
    "name": "CONCEPTO_BOX_V1",
    "anchor": r"\bCONCEPTO\b",
    "stop": r"\bCOSTO\s+DIRECTO\b",
    "y_tol_mult": 0.4,
    # optional column clamp; leave None until you measure typical ranges
    "x_min": None,
    "x_max": None,
}

CONCEPTO_BOX_PROFILEV1_1 = {
    "name": "CONCEPTO_BOX_V1_1",
    "anchor": r"\bCONCEPTO\b|\bCONCEPTO\s*:",

    # Per-profile stop words (yes, per profile)
    "stop_words": [
        "MANO DE OBRA",
        "MATERIALES",
        "EQUIPO",
        "SUBCONTRATOS",
        "COSTO DIRECTO",
        "UNIDAD",
        "RENDIMIENTO",
    ],

    # Optional geometry clamps (do nothing if None)
    "y_min": 191,   # if set, becomes the START y
    "y_max": None,   # if set, becomes a hard END y cap
    "x_min": None,   # optional left clamp
    "x_max": None,   # optional right clamp

    "y_tol_mult": 0.4,
    "max_pages": 2,
}


PROFILE_REGISTRY = {
    # Valores
    # IMPORTANT: value is an *instance*, not a dict
    "DE1_SUBTOTALES": Profile_DE1_Subtotales(),
    
    # new token-based profile
    "PUE_SECTION_BOX_V1": PUE_SECTION_BOX_PROFILE,


    #Conceptos
    "CONCEPTO_BOX_V1" : CONCEPTO_BOX_PROFILE,

    "CONCEPTO_BOX_V1_1" : CONCEPTO_BOX_PROFILEV1_1,

    
}
