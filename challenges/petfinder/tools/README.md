# PetFinder dataset audit tool

Run this against the competition's permitted downloaded starter data before
choosing features, labels or a model.

```bash
python challenges/petfinder/tools/dataset_audit.py /path/to/petfinder-data \
  --output challenges/petfinder/dataset_audit.local.json
```

The report contains file names, byte sizes, SHA-256 hashes, CSV headers,
row counts, missing-value counts and duplicate-row counts. It does not emit
row-level values, decode images, contact PetFinder, or modify source files.

Keep the generated local audit report out of Git if it contains private
dataset paths or metadata. Do not commit competition datasets, images,
credentials, or restricted source data.

## Data selection gate

Do not build the fundraising model until the audit and official data
dictionary establish:
- what each column means and its permitted use;
- whether a target label exists and what it measures;
- whether records can be linked without leakage;
- whether the data licence/rules permit the intended use;
- which fields are sensitive or should be excluded.

Synthetic data may be used for interface and workflow testing, but synthetic
validation must never be presented as evidence of real-world model performance.
