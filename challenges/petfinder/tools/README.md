# PetFinder dataset audit tool

Run this against the competition's permitted data from a Kaggle notebook or
another environment with the files already available.

```bash
python challenges/petfinder/tools/dataset_audit.py /path/to/petfinder-data \
  --output challenges/petfinder/dataset_audit.local.json
```

The report inventories all files and records byte sizes. It hashes and profiles
CSV/JSON/text metadata, including CSV headers, row counts, missing values and
duplicate counts. Binary files (including JPG images) are inventoried but are
not read or hashed by default. No row-level values are emitted, images are not
decoded, no network requests are made, and source files are not modified.

Keep generated audit reports out of Git if they contain private paths or
metadata. Do not commit competition datasets, images, credentials, or
restricted source data.

## Data selection gate

Do not build the fundraising model until the official data dictionary and
audit establish:
- what each column means and its permitted use;
- whether a target label exists and what it measures;
- whether records can be linked without leakage;
- whether the data licence/rules permit the intended use;
- which fields are sensitive or should be excluded.

Adoption speed and Pawpularity are not donation labels. Synthetic data may be
used for interface and workflow tests, but synthetic validation must never be
presented as evidence of real-world model performance.
