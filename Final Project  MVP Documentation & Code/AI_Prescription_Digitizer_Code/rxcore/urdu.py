"""Urdu patient instruction from a parsed schedule.

An instruction is produced only from a complete, unambiguous schedule; otherwise
the fixed "not clear, confirm with pharmacist" sentence is returned. When the
schedule gives times per day but no amount, the text says the amount is as written
on the prescription, so the patient is never told a quantity nobody wrote.
The wording templates still need review by a pharmacist or doctor.
"""

UNCLEAR = "ہدایت واضح نہیں، فارماسسٹ سے تصدیق کریں۔"
TEMPLATES_REVIEWED = False

SLOT_UR = {
    "morning": "صبح",
    "noon": "دوپہر",
    "evening": "شام",
    "night": "رات"
}

COUNT_UR = {
    "1": "ایک", "2": "دو", "3": "تین", "4": "چار", "5": "پانچ",
    "1.5": "ڈیڑھ", "2.5": "ڈھائی"
}

UNIT_UR = {
    "Tablet": "گولی", "Capsule": "کیپسول", "Syrup": "شربت", "Suspension": "شربت",
    "Injection": "انجکشن", "Drops": "قطرے", "Cream": "کریم", "Ointment": "مرہم",
    "Lotion": "لوشن", "Gel": "جیل",
    "Inhaler": "انہیلا", "Sachet": "ساشے", "Spray": "سپرے"
}

TIMES_UR = {1: "ایک", 2: "دو", 3: "تین", 4: "چار"}
FOOD_UR = {
    "after_meal": "کھانے کے بعد",
    "before_meal": "کھانے سے پہلے",
    "empty_stomach": "نہار منہ"
}
DURATION_UR = {"days": "دن", "weeks": "ہفتے", "months": "ماہ"}


def _quantity(dose, form):
    unit = UNIT_UR.get(form, "خوراک")
    if dose == "1/2":
        return ("آدھی " if unit == "گولی" else "آدھا ") + unit
    return "%s %s" % (COUNT_UR.get(dose, dose), unit)


def _join(parts):
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return " اور ".join(parts)
    return "، ".join(parts[:-1]) + " اور " + parts[-1]


def urdu_instruction(form, frequency, duration=None, food=None, **kwargs):
    """Return dict with text and complete status."""
    if not frequency or frequency.get("ambiguous"):
        return {"text": UNCLEAR, "complete": False}

    schedule = frequency.get("schedule") or {}
    freq_code = frequency.get("code", "")

    if "slots" in schedule:
        parts = [SLOT_UR[slot] + " " + _quantity(dose, form)
                 for slot, dose in schedule["slots"].items()
                 if dose not in ("0", "0.0") and slot in SLOT_UR]
        if not parts:
            return {"text": UNCLEAR, "complete": False}
        body = _join(parts)
    elif freq_code in ("2x/day", "BD") or schedule.get("times_per_day") == 2:
        body = "دن میں دو بار، مقدار نسخے کے مطابق"
    elif freq_code in ("3x/day", "TDS") or schedule.get("times_per_day") == 3:
        body = "دن میں تین بار، مقدار نسخے کے مطابق"
    elif freq_code in ("4x/day", "QID") or schedule.get("times_per_day") == 4:
        body = "دن میں چار بار، مقدار نسخے کے مطابق"
    elif freq_code in ("1x/day", "OD") or schedule.get("times_per_day") == 1:
        body = "روزانہ ایک بار، مقدار نسخے کے مطابق"
    elif schedule.get("as_needed"):
        body = "صرف ضرورت پڑنے پر، مقدار نسخے کے مطابق"
    else:
        return {"text": UNCLEAR, "complete": False}

    if food and food.get("code") in FOOD_UR:
        body += "، " + FOOD_UR[food["code"]]

    if duration and duration.get("unit") in DURATION_UR:
        val = duration.get("value", "")
        unit_str = DURATION_UR[duration["unit"]]
        body += "، %s %s تک" % (val, unit_str)

    body += "۔"
    return {"text": body, "complete": True}
