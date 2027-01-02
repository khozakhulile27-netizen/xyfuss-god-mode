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
- No official dataset ZIP, data dictionary, schema, provenance manifest, or model results have been verified yet.
- No performance numbers or completion claims may be made until official files are available and the notebook trains successfully.

## Official ZIP ingestion contract

The competition archive has not been downloaded in this environment, so its exact member filenames, target column, train/validation split, metric, and data-dictionary format are **not verified**. Do not assume conventional names such as `train.csv` or `test.csv`; the accepted names are whatever the downloaded official archive actually contains. This repository does not yet claim an exact list of competition filenames.

When the original Kaggle download ZIP is available:

1. Keep the unmodified ZIP and record its SHA-256. Supply it with `python challenges/petfinder/pipeline.py --ingest-zip /path/to/original.zip --extract-to challenges/petfinder/data/official`.
2. The archive must be a readable, CRC-valid ZIP with at least one non-empty `.csv` dataset. All member paths must be relative, traversal-free, unencrypted, non-symlink files. The ingester currently caps archives at 10,000 files, 20 GiB per uncompressed member, 50 GiB total uncompressed, and a 1,000:1 compression ratio; it refuses to overwrite an existing destination.
3. It extracts the actual member paths without renaming them, hashes each extracted file and the ZIP, profiles each CSV's row count, columns, dtypes and missingness, and writes `dataset_manifest.json`. Names containing `dictionary`, `data_description`, `readme`, `license`, or `rules` are surfaced as likely documentation; a human must inspect the document content and the archive's actual filenames.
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
