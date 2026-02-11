# src/stage3/header_parsers.py
from __future__ import annotations
import re

def extract_contrato(text: str) -> str | None:
    m = re.search(r"CONTRATO\s*[:\-]\s*([A-Z0-9\-\./]+)", text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return None


def extract_partida(text: str, partida_regex: str | None = None) -> str | None:
    if partida_regex:
        m = re.search(partida_regex, text, re.IGNORECASE)
        if m:
            return m.group(1).strip()

    m = re.search(r"PARTIDA\s*[:\-]\s*([0-9\-\.]+)", text, re.IGNORECASE)
    if m:
        return m.group(1).strip()

    m = re.search(r"\b\d{1,3}-\d{1,4}\b", text)
    if m:
        return m.group(0)
    return None


def extract_unidad(text: str, unidad_regex: str | None = None) -> str | None:
    if unidad_regex:
        m = re.search(unidad_regex, text, re.IGNORECASE)
        if m:
            return m.group(1).strip().upper()

    m = re.search(r"UNIDAD\s*[:\-]\s*([A-ZÁÉÍÓÚ]+)", text, re.IGNORECASE)
    if m:
        return m.group(1).strip().upper()

    units = ["PZA", "M", "M2", "M3", "HRS", "KG", "L", "LTS", "JORN.", "JUNTA"]
    for u in units:
        if re.search(rf"\b{re.escape(u)}\b", text):
            return u
    return None
