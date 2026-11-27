---
title: AI Prescription Digitizer
emoji: 💊
colorFrom: teal
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# AI-Powered Handwritten Prescription Digitization System

Final Year Project, BS Artificial Intelligence (2023–2027), Department of Artificial Intelligence,
The Islamia University of Bahawalpur. Author: Ali Muhammad Younis.

The system reads a photo of a handwritten prescription with a vision-language model (VLM), turns
each medicine line into structured fields (form, name, strength, frequency, duration, food
instruction), flags anything doubtful, and hands the result to a pharmacist who corrects, confirms
and locks it. It can show and speak a Urdu instruction for the patient and export the approved
record as JSON or as an HL7 FHIR R4 Bundle.

**It is an assistive tool.** It does not prescribe, diagnose, dispense or change doses, and nothing
is approved without a named pharmacist ticking every row.

## Status (v2.1.2, 2026-11-26)

| Part | State |
|---|---|
| Upload, image-quality gate, model call, parsing, flags, Urdu text, review, approve/lock, audit trail | Built; 99 automated tests pass (`pytest`) |
| Second-model cross-check, duplicate-medicine checks, records page, FHIR export, access code | Built and tested |
| Accuracy | **Not measured yet.** A run on 2026-11-15 used labels converted from the old dataset, which turned out to be wrong, so its numbers mean nothing (see `reports/invalid_unverified_labels/`). Real labels must be typed by hand from the photos, then `evaluate.py` is re-run. |
| Reference medicine list (`data/formulary.csv`) | 936 rows compiled by hand for the demo. **Not checked against DRAP registration records.** Every row is marked `verified=no`. |
| FHIR export | Bundle passes structural validation with `fhir.resources` (R4B). Not checked with the official HL7 validator and not sent to any hospital system. |
| Urdu voice | Online Microsoft Edge voice (`edge-tts`) when internet is available, otherwise the browser's own voice; Urdu support depends on the device. |
| Drug-interaction checks, dose-range checks, more languages, physician adaptation | Future work, **not implemented** |

## How it works

```
photo ──> quality gate ──> VLM transcription ──> line classifier ──> rule-based parser
          (blank / tiny     (temperature 0,       (medicine / lab /     (form, name, strength,
           / blurry)         transcribe only,      note; patient lines    frequency, duration,
                             [?] for unclear)      are dropped)           food) + flags
                                                         │
               reference list: exact match = info only,  │  fuzzy match = suggestion + flag,
               never replaces what was written           ▼
                                  pharmacist review (edit, add, delete, tick every row)
                                                         │
                                  approved record (locked, audit trail) ──> JSON / FHIR R4
```

Safety rules built into the code:

- The model is told to copy letters, not to correct them, and to mark unclear text with `[?]`.
- A medicine name is never replaced by a list entry. A near match is shown as a suggestion and flagged.
- If a second model is configured and reads a different name or strength, the row is flagged red.
- A Urdu instruction is produced only from a complete, unambiguous schedule. Otherwise the text is
  "ہدایت واضح نہیں، فارماسسٹ سے تصدیق کریں۔". When only "twice a day" is written, the text says the
  amount is as written on the prescription; it never invents a quantity.
- If the model's reply was cut off, the screen warns that lines may be missing.
- Approval is refused by the server unless a pharmacist name is given and every row is ticked.

## Run it (Windows)

1. Install Python 3.10 or newer from python.org (tick "Add Python to PATH").
2. Double-click `run.bat`. The first run creates `.venv`, installs packages and creates `.env`.
3. Open `.env` and fill in a model (see `.env.example`: Hugging Face Inference Providers, Groq,
   or Ollama on this PC). Put your API key only in `.env`, never in code, screenshots or git.
4. Double-click `run.bat` again and open `http://127.0.0.1:5000`.

Manual start: `python -m venv .venv`, `.venv\Scripts\activate`, `pip install -r requirements.txt`,
`python app.py`.

## Tests

```
pip install -r requirements-dev.txt
pytest -q
```

The tests use a fake model, so they need no key and no internet.

## Measure accuracy (the honest way)

1. Pick photos that are not used for prompt tuning, and remove patient names first.
2. Type what is really written on each photo: `python tools/new_label_entries.py`, then fill
   `data/ground_truth/labels.json`. A second person checks the typing; put both names in the file.
3. `python evaluate.py --labels data/ground_truth/labels.json --split test --out reports`
4. Quote only numbers from the report, with the number of images and the 95% interval it prints.

`data/ground_truth/UNVERIFIED_converted_labels.json` is the old converted data. It is kept for
reference only and must not be used for any reported figure.

## Docker

```
docker build -t rx-digitizer .
docker run --rm -p 7860:7860 --env-file .env -v rx-records:/app/records rx-digitizer
```

The image contains the code and `data/formulary.csv` only. Prescription photos, labels, records and
`.env` are kept out by `.dockerignore`.

## Project structure

```
app.py                 Flask server and REST API
evaluate.py            Evaluation: CER, WER, medicine precision/recall/F1/F2, 95% intervals
rxcore/
  config.py            Settings from .env
  quality.py           Image loading and quality gate (blank, too small, blur, dark)
  recognizer.py        VLM client (OpenAI-compatible chat API), prompt, JSON checking
  parser.py            Rule-based extraction of form, strength, frequency, duration, food
  formulary.py         Reference-list lookup: exact match and fuzzy suggestions
  agreement.py         Comparison of the two models' readings
  pipeline.py          Puts the steps together and adds safety flags
  urdu.py              Urdu instruction from a complete schedule only
  storage.py           Pending reviews, approved records, audit trail, statistics
  fhir.py              FHIR R4 Bundle (MedicationRequest + Provenance)
  metrics.py           CER, WER, Wilson confidence interval
web/                   index.html, app.js, style.css (no inline script; strict CSP)
tools/                 Label helpers, quality-threshold calibration, reference-list builder
tests/                 99 pytest tests
docs/                  ARCHITECTURE.md, VIVA_GUIDE.md, AUDIT_SUMMARY.md
```

## Limitations

- No measured accuracy yet (see Status).
- The reference list is not checked against DRAP, and a missing name says nothing about whether a
  medicine is registered.
- Cloud models receive the photo; use only de-identified photos with a cloud provider, or run
  Ollama locally.
- Pending reviews are kept in memory, so the server runs as one process.
