# Code guide for the supervisor

**Project:** AI-Powered Handwritten Prescription Digitization System
**Student:** Ali Muhammad Younis, BS Artificial Intelligence (2023–2027), IUB
**Version:** 2.1.2

This guide walks through the code in the order a prescription travels through it. Every file named
here exists in the project. Run `pytest -q` to see all 99 tests pass.

## 1. What happens when a photo is uploaded

| Step | File and function | What it does |
|---|---|---|
| 1 | `app.py` → `recognize()` (`POST /api/recognize`) | Receives the photo, checks size and type |
| 2 | `rxcore/quality.py` → `load_image()`, `assess_quality()` | Opens the image (fixes rotation, transparency), rejects blank or tiny images, warns on blur and darkness |
| 3 | `rxcore/recognizer.py` → `VLMRecognizer.transcribe()` | Sends the photo to a vision-language model at temperature 0 with a transcribe-only prompt; checks the JSON reply; marks a cut-off reply |
| 4 | `rxcore/pipeline.py` → `process_image()` | Drops patient-detail lines, keeps medicine lines, attaches an instruction line to the medicine above it (with a flag) |
| 5 | `rxcore/parser.py` → `parse_medicine_line()` | Regular expressions extract form (Tab/Cap/Syp), strength (500mg, 120mg/5ml), frequency (1+0+1, BD, TDS, Urdu صبح شام), duration and food timing |
| 6 | `rxcore/formulary.py` → `Formulary.lookup()` | Exact match adds reference information; near match (Levenshtein ≥ 0.72) is only a suggestion with a flag; it never replaces the text |
| 7 | `rxcore/agreement.py` → `compare_readings()` | Optional second model; disagreement on name or strength is a red flag |
| 8 | `rxcore/urdu.py` → `urdu_instruction()` | Urdu sentence only from a complete schedule, otherwise "ہدایت واضح نہیں، فارماسسٹ سے تصدیق کریں۔" |
| 9 | `web/app.js` | Shows the photo beside editable rows with coloured flags |
| 10 | `app.py` → `approve()` (`POST /api/records`) | Server refuses approval without a pharmacist name and every row ticked; saves a locked record |
| 11 | `rxcore/storage.py` → `save_approved()` | Writes the record with an audit trail of every change the pharmacist made |
| 12 | `rxcore/fhir.py` → `record_to_fhir_bundle()` | Exports MedicationRequest + Provenance (no patient data, no diagnosis) |

## 2. Main design decisions

- **The model only transcribes.** The prompt asks it to copy letters and write `[?]` when unsure.
  Field extraction is done by plain rules in `parser.py`, so the same text always gives the same
  result and every rule has a test.
- **No silent corrections.** The raw line is always kept next to the parsed fields. A reference-list
  match is shown, never substituted.
- **Human approval is enforced by the server,** not only by the web page.
- **Honest evaluation.** `evaluate.py` computes CER, WER, medicine-level precision/recall/F1/F2 and
  Wilson 95% intervals from hand-typed labels. No accuracy is claimed until that is done on real labels.

## 3. Security and privacy in the code

- API keys only in `.env` (ignored by git); `.env.example` has no secrets.
- Optional access code (`APP_ACCESS_CODE`), compared with `hmac.compare_digest`.
- Content-Security-Policy without inline script, `nosniff`, `X-Frame-Options: DENY`, `no-store` on the API.
- Record ids are checked with a regular expression before any file is opened.
- Patient-detail lines are dropped before anything is stored.

## 4. Tests (`tests/`)

| File | Covers |
|---|---|
| `test_parser.py` | Strength, frequency, duration, food, Tab/Cap prefixes |
| `test_recognizer.py` | Model reply checking, prompt, HTTP errors |
| `test_urdu_formulary_metrics.py` | Urdu sentences, reference lookup, CER/WER |
| `test_api.py` | Upload, approval rules, records, access code |
| `test_enhancements.py` | Second reader, duplicates, FHIR, statistics |
| `test_evaluate.py` | Evaluation scoring and report |
| `test_fixes_v211.py` | Regression tests for the 2.1.1 bug fixes |
| `test_review_fixes.py` | Regression tests for the 2.1.2 review fixes |

## 5. What is not done yet

- Accuracy on real, hand-typed labels.
- Checking the reference list against DRAP registration records.
- Drug-interaction and dose-range checks (need a licensed, cited source).
- Validation with the official HL7 FHIR validator.
