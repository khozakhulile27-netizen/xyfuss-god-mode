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
- A dedicated implementation, dataset manifest, model pipeline and public notebook have **not yet been verified in the repository**.
- The actual Kaggle dataset files and data dictionary must be inspected before choosing a target, feature set or model. No performance numbers may be claimed before running the notebook.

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
