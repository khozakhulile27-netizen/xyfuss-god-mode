# PetFinder.my — AI Fur Good

**Official competition:** https://www.kaggle.com/competitions/petfinder-ai-fur-good
**Organiser brief:** https://www.petfinder.my/AIFurGood
**Final deadline:** 28 February 2027, 23:59 UTC
**Entry/team-merger deadline:** 21 February 2027, 23:59 UTC

## Competition objective

Build a working digital fundraising system that helps PetFinder.my, animal shelters and individual rescuers raise money online. The product may be a standalone website/mobile app or an add-on/service integrated with PetFinder.my. Data science or machine learning must perform meaningful work in the product; it cannot be a decorative or bolted-on model.

## Non-negotiable rules

- Use the official starter datasets, properly licensed external data, synthetic data, or a documented combination.
- Never scrape or query the live PetFinder.my website or app.
- Keep the product digital: no physical merchandise, warehousing or delivery logistics.
- The public Kaggle notebook must run end to end and contain the analysis/model behind the product.
- Demonstrate the system on fresh inputs and explain model validation, baselines and error analysis.
- Explain who pays, how money reaches PetFinder.my/shelters/rescuers, which payment/sponsor integrations are simulated, and realistic monthly hosting/inference cost per 1,000 active users versus expected funds raised.
- Do not process real donations or payments in the prototype without an explicitly approved, compliant payment integration.

## Required submission package

1. Working live digital fundraising product, testable on fresh inputs.
2. Public Kaggle notebook attached under Project Files, reproducible end to end.
3. Public project URL and public GitHub repository if code is outside the notebook.
4. Kaggle write-up of no more than 1,500 words.
5. Media gallery with cover image and product screenshots.
6. Public YouTube walkthrough no longer than three minutes.
7. Hosting and inference cost estimate per 1,000 users and an explanation of expected fundraising value.

## XYFUSS build sequence

1. Obtain and inspect the official competition datasets, data dictionary, rules and licences. Record file hashes, provenance, schema and missingness.
2. Select one fundraising use case only after the available data has been profiled. Define a measurable target and a simple baseline.
3. Build a reproducible preprocessing and model pipeline with train/validation separation and leakage checks.
4. Evaluate model quality and error cases; document limitations and fairness/privacy risks.
5. Connect model outputs to a complete digital fundraising journey (campaign creation, suggested action/amount or engagement, simulated checkout, receipt/ledger and shelter/rescuer view).
6. Add abuse/bot safeguards and low-cost operation measurements.
7. Test fresh inputs, mobile usability and failure states; prepare screenshots, video and write-up.

## Current verified build status

- Competition instructions and submission requirements have been reviewed from the official Kaggle and organiser pages.
- A dedicated dataset profiling/manifest pipeline, test, and public safe fundraising demonstration are implemented.
- Kaggle authentication secrets `KAGGLE_USERNAME` and `KAGGLE_KEY` are available in this environment.
- Kaggle API/download is currently blocked because `api.kaggle.com` does not resolve in the execution network.
- The owner reports inspecting a local 3 GB ZIP named `petfinder-ai-fur-good.zip` in Termux. This workspace cannot access that archive, so these inventories are owner-reported and have not been independently rechecked here.
- The reported archive contains two distinct Kaggle datasets. Neither is represented as the current AI Fur Good competition's official target data.
- The Pawpularity training and held-out validation pipeline and standalone notebook are implemented. They have only been exercised on test fixtures in this repository; no Pawpularity validation metrics have yet been generated from the real CSV.
- No performance numbers or completion claims may be made until the owner's actual CSV is supplied and the pipeline output is inspected.

## Dataset choice and provenance

The owner-reported inventory is:

| Separate dataset | Owner-reported files and counts | Target | Intended use here |
|---|---|---|---|
| PetFinder Adoption Prediction | `petfinder-adoption-prediction/train/train.csv` (14,993 rows); test CSV (3,972 rows); 58,311 train and 14,465 test images | `AdoptionSpeed` (owner-reported training counts: 0=410, 1=3,090, 2=4,037, 3=3,259, 4=4,197) | Not selected: adoption speed is not a fundraising target and cannot establish donation response or campaign value. |
| PetFinder Pawpularity Score | `petfinder-pawpularity-score/train.csv` (9,912 rows); test CSV (8 rows); 9,912 train and 8 test images | `Pawpularity` | Selected as a limited external proxy: estimate the supplied image-appeal score from its tabular image metadata. The score is not a donation, campaign-success, or adoption outcome. |

This selection supports only a potential campaign-media triage experiment (for example, helping a rescuer compare supplied metadata for candidate images). The current demo does **not** call this model, and a Pawpularity score must not be presented as evidence that an image will raise more money. The adoption dataset is not combined with Pawpularity in training, validation, notebook, or metrics.

These counts and paths came from the owner inspecting their local archive. They are provenance notes, not an independent archive verification. The local ZIP is not in this checkout. The team's Kaggle competition/data terms, permitted reuse, attribution, and any restrictions on models or derived artifacts must be checked and accepted by the owner before public use. Do not commit or redistribute the 3 GB archive, extracted source datasets, or images. Keep any local data and output report out of Git.

## Pawpularity training and validation

With the real Pawpularity archive available locally, extract/profile only the tabular/docs files (image files are deliberately skipped):

```sh
python challenges/petfinder/pipeline.py \
  --ingest-zip /path/to/petfinder-ai-fur-good.zip \
  --extract-to /path/to/private/petfinder-extracted
python challenges/petfinder/pipeline.py \
  --train-pawpularity /path/to/private/petfinder-extracted/petfinder-pawpularity-score/train.csv \
  --provenance owner-supplied-pawpularity-zip \
  --output /path/to/private/pawpularity-validation.json
```

The ingestion report hashes the original ZIP and extracted tables/docs, records actual archive member paths and CSV schemas, and does not claim independent source verification. It supports up to 200,000 ZIP members (the owner reports 173,794), checks CRC, unsafe paths, symlinks, encryption, and configured size/ratio limits, and does not extract image payloads. Its data dictionary filename matches are candidates only; inspect the actual document and applicable rules manually.

The Pawpularity pipeline uses only numeric/bool metadata columns, excludes `Id` and the target, rejects missing targets, and performs a fixed-seed 80/20 random row split (`random_state=42` by default). It compares a training-mean baseline against a median-imputed 400-tree Random Forest regressor. Reported validation measures are RMSE, MAE, and R²; the JSON includes CSV SHA-256, feature list, split sizes, target summary and up to ten largest absolute-error cases. The results are about `Pawpularity` prediction only; no Kaggle test labels are used, and the 8-row challenge test set is not used for validation.

The notebook at `challenges/petfinder/notebook.ipynb` independently reproduces that baseline/model comparison and error review when the Pawpularity CSV is mounted at `/kaggle/input/petfinder-pawpularity-score/train.csv`. No values have been filled in as results. The actual held-out metrics, target distribution from the file, data dictionary/licence review, richer error analysis, model-to-demo integration, and any evidence of real fundraising lift remain pending.

## Official ZIP ingestion contract

The competition archive has not been downloaded in this environment, so its exact member filenames, target column, train/validation split, metric, and data-dictionary format are **not verified**. Do not assume conventional names such as `train.csv` or `test.csv`; the accepted names are whatever the downloaded official archive actually contains. This repository does not yet claim an exact list of competition filenames.

When the original Kaggle download ZIP is available:

1. Keep the unmodified ZIP and record its SHA-256. Supply it with `python challenges/petfinder/pipeline.py --ingest-zip /path/to/original.zip --extract-to challenges/petfinder/data/official`.
2. The archive must be a readable, CRC-valid ZIP with at least one non-empty `.csv` dataset. All member paths must be relative, traversal-free, unencrypted, non-symlink files. The ingester currently caps archives at 200,000 files, 20 GiB per uncompressed member, 50 GiB total uncompressed, and a 1,000:1 compression ratio; it refuses to overwrite an existing destination.
3. It extracts supported tabular/documentation files only (CSV, TXT, MD, PDF, JSON, XLSX, HTML and likely documentation names), skips other files such as images, hashes the ZIP and extracted files, profiles extracted CSVs' row count, columns, dtypes and missingness, and writes `dataset_manifest.json`. Names containing `dictionary`, `data_description`, `readme`, `license`, or `rules` are surfaced as likely documentation; a human must inspect the document content and archive filenames.
4. Verify the archive came from Kaggle competition `petfinder-ai-fur-good`, review its data dictionary, licences/rules, prediction target, allowed features, official metric and prescribed split before marking provenance official or fitting/evaluating a competition model. A user-supplied ZIP is marked **not independently verified**; synthetic test archives are only for testing ingestion.
5. Once those checks are done, document the chosen target and metric, then update the notebook and training entry point to use only verified official files. Until then official model evaluation remains pending.

## Acceptance gates

- [ ] Official Kaggle entry/rules acceptance confirmed by the owner.
- [ ] Dataset manifest and licence/provenance checks complete.
- [ ] Baseline and meaningful ML model run end to end.
- [ ] Held-out validation and error analysis documented.
- [ ] Working digital fundraising workflow tested on fresh inputs.
- [ ] No live PetFinder scraping or real payment processing in the prototype.
- [ ] Hosting/inference cost per 1,000 users measured.
- [ ] Public notebook, project URL, write-up, screenshots and demo ready.
- [ ] Kaggle confirms the final submission was received.
