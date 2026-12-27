# Novartis — Breast Cancer Progression Prediction

**Official competition:** https://www.kaggle.com/competitions/novartis-breastcancer  
**Organiser:** Novartis / Kaggle  
**Entry and team-merger deadline:** 11 March 2027, 23:59 UTC  
**Final submission deadline:** 18 March 2027, 23:59 UTC

## Competition objective

Use early clinical records to rank the relative risk of earlier breast-cancer disease worsening/progression. The task is a competition prediction exercise using the permitted dataset and competition evaluation protocol. It is not a clinical decision-support product and XYFUSS must never present predictions as medical advice or treatment recommendations.

## Rules and evidence gates

- Accept the official Kaggle rules before the entry deadline.
- Read the competition data dictionary, target definition, evaluation metric, allowed data, code-competition execution limits and exact submission schema before modelling.
- Respect Kaggle's code competition restrictions, including the competition's stated offline/runtime rules.
- Keep patient data private; never copy raw clinical records into public documentation, commits, issue trackers or logs.
- Use leakage-aware validation that mirrors the competition split and target definition.
- Report the official metric, subgroup performance where permitted, uncertainty/error analysis and limitations.
- Do not claim medical validity, clinical utility or patient-level treatment guidance.

## Required competition artefacts

1. Reproducible Kaggle notebook using the official permitted dataset.
2. Data-quality and missingness report that does not expose patient-identifying information.
3. Simple baseline and one or more justified models.
4. Validation that follows the official metric and avoids temporal/target leakage.
5. Error analysis, subgroup checks where permitted, and limitations.
6. Correct competition-format prediction file and evidence that Kaggle accepted the submission.

## XYFUSS build sequence

1. Inspect the official competition page, rules, data dictionary and notebook environment.
2. Profile training/test files, target/censoring structure, time windows and missingness without exposing row-level data.
3. Establish a transparent baseline.
4. Choose methods consistent with the actual target and metric (for example, survival/risk-ranking methods only if supported by the official target definition).
5. Validate with the official metric and a leakage-aware split; record reproducible seeds and environment.
6. Compare model performance with the baseline, inspect errors and subgroup stability, and document uncertainty.
7. Generate the exact required submission format and verify it against the competition schema.
8. Prepare the Kaggle notebook and submission evidence.

## Current verified build status

- The official Kaggle competition is identified and its high-level objective and dates are recorded.
- The exact metric, data schema, submission format and runtime details must be read from the official competition tabs after access to the competition data/rules.
- No Novartis-specific dataset pipeline, trained model, validation result or accepted submission has yet been verified in this repository.
- Do not invent scores or treat the model as medically validated.

## Acceptance gates

- [ ] Owner's Kaggle entry/rules acceptance confirmed.
- [ ] Official data dictionary, metric, submission schema and runtime restrictions recorded.
- [ ] Dataset privacy and provenance checks complete.
- [ ] Baseline and candidate model run reproducibly.
- [ ] Leakage-aware validation and error analysis complete.
- [ ] Correct prediction file generated and schema-checked.
- [ ] Public notebook contains no credentials or patient-identifying data.
- [ ] Kaggle confirms the final submission was received.
