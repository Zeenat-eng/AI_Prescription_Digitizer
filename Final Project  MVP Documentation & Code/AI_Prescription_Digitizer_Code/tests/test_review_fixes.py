"""Tests for the fixes made in the 2.1.2 review."""
import csv
import re
from pathlib import Path

from conftest import FakeRecognizer, make_image
from rxcore.formulary import Formulary
from rxcore.pipeline import process_image
from rxcore.recognizer import USER_PROMPT, _extract_json, normalise_transcription
from rxcore.urdu import UNCLEAR, urdu_instruction

ROOT = Path(__file__).resolve().parent.parent


def _png(img):
    import io
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def run(settings, lines):
    rec = FakeRecognizer()
    rec.reply = {"readable": True, "lines": lines}
    return process_image(make_image(), rec, settings, Formulary.from_csv(settings.formulary_path))


def test_prompt_does_not_prime_the_model_with_brand_names():
    # Listing brands in the prompt pushes the model to "see" them on any page.
    for brand in ("Capoten", "Delanzo", "Ascard", "Augmentin", "Panadol"):
        assert brand not in USER_PROMPT


def test_cut_off_reply_is_marked_truncated():
    cut = '{"readable": true, "lines": [{"text": "Tab A 5mg", "kind": "medicine"}, {"text": "Tab B'
    out = normalise_transcription(_extract_json(cut))
    assert out["truncated"] is True and [l["text"] for l in out["lines"]] == ["Tab A 5mg"]
    whole = '{"readable": true, "lines": [{"text": "Tab A 5mg", "kind": "medicine"}]}'
    assert normalise_transcription(_extract_json(whole))["truncated"] is False


def test_truncated_reading_shows_a_warning(settings):
    rec = FakeRecognizer()
    rec.reply = {"readable": True, "truncated": True,
                 "lines": [{"text": "Tab Panadol 500mg 1+0+1", "kind": "medicine", "unclear": False}]}
    r = process_image(make_image(), rec, settings, Formulary.from_csv(settings.formulary_path))
    assert r["warnings"] and "cut off" in r["warnings"][0]


def test_medicine_line_without_a_name_is_never_merged_away(settings):
    r = run(settings, [
        {"text": "Tab Panadol 500mg 1+0+1", "kind": "medicine", "unclear": False},
        {"text": "[?] 1+1+1", "kind": "medicine", "unclear": True}])
    assert len(r["medicines"]) == 2


def test_instruction_note_is_attached_with_a_flag(settings):
    r = run(settings, [
        {"text": "Tab Panadol 500mg", "kind": "medicine", "unclear": False},
        {"text": "1+0+1 after meal", "kind": "note", "unclear": False}])
    assert len(r["medicines"]) == 1
    med = r["medicines"][0]
    assert med["frequency"]["code"] == "1+0+1"
    assert "instruction_attached" in [f["code"] for f in med["flags"]]


def test_urdu_never_states_a_quantity_nobody_wrote():
    out = urdu_instruction("Tablet", {"code": "BD", "schedule": {"times_per_day": 2}, "ambiguous": False})
    assert out["complete"] and "مقدار نسخے کے مطابق" in out["text"]
    assert urdu_instruction("Tablet", None)["text"] == UNCLEAR


def test_formulary_is_honest_and_clean():
    lines = (ROOT / "data" / "formulary.csv").read_text(encoding="utf-8").splitlines()
    assert "NOT checked against DRAP" in lines[0]
    rows = list(csv.DictReader(lines[1:]))
    assert len(rows) > 100
    for r in rows:
        assert r["verified"] == "no" and r["source"] == "compiled-unverified"
        assert r["brand"].strip() and '"' not in r["brand"]
        # an ingredient name must not point to a combination product
        b, g = r["brand"].lower(), r["generic"].lower()
        if re.search(r"[+()]", g) and b != g:
            assert b not in g, r


def test_no_fake_ground_truth_is_used_by_default():
    assert not (ROOT / "data" / "ground_truth" / "labels.json").exists()


def test_tts_has_no_unofficial_fallback():
    src = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "translate.google" not in src and '"public, max-age' not in src
