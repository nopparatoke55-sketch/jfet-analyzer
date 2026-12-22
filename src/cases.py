"""Canonical EE01-EE09 cases and parameter metadata for Lab 06.

Units used throughout the UI and solver: V, kOhm, mA, and mA/V^2 for K.
"""

from __future__ import annotations

from copy import deepcopy

# Field metadata shared by the web UI and server-side validation.
FIELD_META: dict[str, dict] = {
    "vdd": {"label": "VDD", "unit": "V", "min": 0.5, "max": 60, "step": 0.5},
    "rd": {"label": "RD", "unit": "kΩ", "min": 0, "max": 100, "step": 0.1},
    "rs": {"label": "RS", "unit": "kΩ", "min": 0.01, "max": 100, "step": 0.1},
    "r1": {"label": "R1", "unit": "kΩ", "min": 0.1, "max": 10000, "step": 10},
    "r2": {"label": "R2", "unit": "kΩ", "min": 0.1, "max": 10000, "step": 10},
    "vg": {"label": "VG", "unit": "V", "min": -20, "max": 20, "step": 0.1},
    "idss": {"label": "IDSS", "unit": "mA", "min": 0.1, "max": 100, "step": 0.1},
    "vp": {"label": "VP = VGS(off)", "unit": "V", "min": -50, "max": -0.1, "step": 0.1},
    "vt": {"label": "VT", "unit": "V", "min": 0.1, "max": 20, "step": 0.1},
    "k": {"label": "K", "unit": "mA/V²", "min": 0.01, "max": 50, "step": 0.01},
}

DEVELOPED_NOTES = {
    "EE01": (
        "JFET Fixed Bias — V_GS ถูกกำหนดจากแหล่งจ่าย V_G โดยตรง "
        "(Source ต่อกราวด์) จึงไม่มี feedback จาก R_S "
        "ค่าตัวอย่าง EE01 เลือกเองให้สอดคล้องกับ EE02 (VG = -2 V)"
    ),
    "EE05": (
        "d-MOSFET Self-Bias — Gate อ้างกราวด์ผ่าน R_G และ R_S สร้าง V_GS = -I_D·R_S "
        "ค่าเลือกเองให้ขนานกับ EE02 เพื่อเปรียบเทียบกับ JFET"
    ),
}

CASES: list[dict] = [
    {
        "id": "EE01",
        "device": "JFET",
        "device_label": "N-channel JFET",
        "bias": "fixed",
        "bias_label": "Fixed Bias",
        "fields": ["vdd", "rd", "vg", "idss", "vp"],
        "defaults": {"vdd": 15.0, "rd": 2.0, "vg": -2.0, "idss": 8.0, "vp": -4.0},
        "note": DEVELOPED_NOTES["EE01"],
    },
    {
        "id": "EE02",
        "device": "JFET",
        "device_label": "N-channel JFET",
        "bias": "self",
        "bias_label": "Self-Bias",
        "fields": ["vdd", "rd", "rs", "idss", "vp"],
        "defaults": {"vdd": 15.0, "rd": 2.0, "rs": 1.0, "idss": 8.0, "vp": -4.0},
        "note": "JFET Self-Bias — V_G ≈ 0 และ V_GS = -I_D·R_S (จุดตัด Transfer กับ Bias Line)",
    },
    {
        "id": "EE03",
        "device": "JFET",
        "device_label": "N-channel JFET",
        "bias": "divider",
        "bias_label": "Voltage-Divider Bias",
        "fields": ["vdd", "rd", "rs", "r1", "r2", "idss", "vp"],
        "defaults": {
            "vdd": 15.0, "rd": 1.0, "rs": 1.0, "r1": 400.0, "r2": 100.0,
            "idss": 8.0, "vp": -4.0,
        },
        "note": "JFET Voltage-Divider — V_G = V_DD·R2/(R1+R2) และ V_GS = V_G − I_D·R_S (V_G ≠ V_GS)",
    },
    {
        "id": "EE04",
        "device": "d-MOSFET",
        "device_label": "N-channel d-MOSFET",
        "bias": "fixed",
        "bias_label": "Fixed Bias",
        "fields": ["vdd", "rd", "vg", "idss", "vp"],
        "defaults": {"vdd": 15.0, "rd": 0.5, "vg": 1.0, "idss": 8.0, "vp": -4.0},
        "note": "d-MOSFET Fixed Bias — ทำงานได้ทั้ง V_GS ลบ/ศูนย์/บวกภายใต้ Shockley model",
    },
    {
        "id": "EE05",
        "device": "d-MOSFET",
        "device_label": "N-channel d-MOSFET",
        "bias": "self",
        "bias_label": "Self-Bias",
        "fields": ["vdd", "rd", "rs", "idss", "vp"],
        "defaults": {"vdd": 15.0, "rd": 1.0, "rs": 1.0, "idss": 8.0, "vp": -4.0},
        "note": DEVELOPED_NOTES["EE05"],
    },
    {
        "id": "EE06",
        "device": "d-MOSFET",
        "device_label": "N-channel d-MOSFET",
        "bias": "divider",
        "bias_label": "Voltage-Divider Bias",
        "fields": ["vdd", "rd", "rs", "r1", "r2", "idss", "vp"],
        "defaults": {
            "vdd": 15.0, "rd": 0.5, "rs": 0.2, "r1": 400.0, "r2": 100.0,
            "idss": 8.0, "vp": -4.0,
        },
        "note": "d-MOSFET Voltage-Divider — V_G จาก R1/R2 ร่วมกับ V_S = I_D·R_S",
    },
    {
        "id": "EE07",
        "device": "e-MOSFET",
        "device_label": "N-channel e-MOSFET",
        "bias": "fixed",
        "bias_label": "Fixed Bias",
        "fields": ["vdd", "rd", "vg", "vt", "k"],
        "defaults": {"vdd": 15.0, "rd": 2.0, "vg": 4.0, "vt": 2.0, "k": 1.0},
        "note": "e-MOSFET Fixed Bias — ต้องมี V_GS > V_T จึงนำกระแส (Square-law)",
    },
    {
        "id": "EE08",
        "device": "e-MOSFET",
        "device_label": "N-channel e-MOSFET",
        "bias": "divider",
        "bias_label": "Voltage-Divider Bias",
        "fields": ["vdd", "rd", "rs", "r1", "r2", "vt", "k"],
        "defaults": {
            "vdd": 15.0, "rd": 2.0, "rs": 0.5, "r1": 200.0, "r2": 100.0,
            "vt": 2.0, "k": 0.5,
        },
        "note": "e-MOSFET Voltage-Divider — V_G ต้องสูงกว่า V_T และ V_GS = V_G − I_D·R_S",
    },
    {
        "id": "EE09",
        "device": "e-MOSFET",
        "device_label": "N-channel e-MOSFET",
        "bias": "feedback",
        "bias_label": "Drain-to-Gate Feedback Bias",
        "fields": ["vdd", "rd", "vt", "k"],
        "defaults": {"vdd": 12.0, "rd": 2.0, "vt": 2.0, "k": 1.0},
        "note": "e-MOSFET Drain-to-Gate Feedback — Gate ต่อ Drain ผ่าน R_G (I_G ≈ 0) ⇒ V_G ≈ V_D ⇒ V_GS ≈ V_DS",
    },
]

CASE_BY_ID = {case["id"]: case for case in CASES}
SUPPORTED_COMBOS = {(case["device"], case["bias"]) for case in CASES}


def get_case(case_id: str) -> dict | None:
    return CASE_BY_ID.get(case_id)


def case_payload(case: dict) -> dict:
    """JSON-ready case description including ordered field metadata."""
    fields = []
    for name in case["fields"]:
        meta = FIELD_META[name]
        fields.append(
            {
                "name": name,
                "label": meta["label"],
                "unit": meta["unit"],
                "min": meta["min"],
                "max": meta["max"],
                "step": meta["step"],
                "default": case["defaults"][name],
            }
        )
    return {
        "id": case["id"],
        "device": case["device"],
        "device_label": case["device_label"],
        "bias": case["bias"],
        "bias_label": case["bias_label"],
        "fields": fields,
        "params": deepcopy(case["defaults"]),
        "note": case.get("note", ""),
    }


def all_cases_payload() -> list[dict]:
    return [case_payload(case) for case in CASES]
