# Audit summary (2026-11-12)

The full report is `AUDIT_REPORT.md` in the original project folder. Main findings about the
old version, each confirmed in the code:

1. **No model read the image.** `app.py` and `index.html` chose medicines from the filename
   ("capoten", "cbc" ...), then from image shape, then from a fixed list (Capoten, Glucophage,
   Lipiget), each with a made-up confidence of 0.97-0.99 and status "VERIFIED".
2. **Ground-truth labels were random.** `03_dataset_annotation_pipeline.py` assigned medicines
   from a 14-item catalog with `random.seed(42)`. Example: photo 57 (a small slip) had the same
   label as photo 1.
3. **Training and evaluation were simulated.** Models were trained on `torch.randn` tensors and
   the "prediction" was a copy of the ground truth. No script loaded a pretrained model.
4. **Published numbers disagree and were not measured.** 98.4% (viva PDF), 94.8% (benchmark CSV)
   and 100% (test report) for the same system.
5. **A Hugging Face access token was stored in `hf_repo/.git/config`.** It must be revoked.
6. **Patient privacy.** Real prescriptions with visible names; one script contained a patient's
   name, age and blood pressure.
7. **Unsupported claims** in the documents: zero hallucination, HIPAA/GDPR compliance, a DRAP
   API, hospital integrations, drug-to-ICD-10 mapping, LoRA 99.8%.

What was kept: the prescription photos and the idea and flow of the review screen.
Version 2.0.0 replaces everything else (see `CHANGELOG.md`).

## Still open

- [ ] Revoke the leaked Hugging Face token and remove it from the git remote URL.
- [ ] Take the old static Space offline or replace it; it still shows invented medicines.
- [ ] Type ground truth for at least 40 photos and run `evaluate.py`.
- [ ] Document where the photos came from and the permission to use them.
- [ ] Remove the old accuracy numbers from the report, FRD, viva guide, CV and LinkedIn posts.
- [ ] Have a pharmacist or doctor review the Urdu wording.
- [ ] Build the reference list from official DRAP publications, with source and date per row.
