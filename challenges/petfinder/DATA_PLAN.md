# PetFinder FurFund — Data and modelling plan

## Product hypothesis

FurFund helps a shelter or rescuer create a transparent digital care campaign.
It recommends campaign actions and explains the evidence behind each
recommendation. A donor can explore a campaign and simulate a contribution.
The prototype does not collect or transfer real money.

## Model decision is data-dependent

Do not assume that adoption speed, photo popularity, campaign response and
donation likelihood are interchangeable targets. They measure different
outcomes. We will only train against a target whose meaning, provenance,
licence and relationship to the product are documented.

Candidate modelling directions, subject to data evidence:
1. Campaign response or engagement propensity, if suitable labelled records
   are available.
2. Campaign action ranking using validated engagement signals.
3. A transparent statistical baseline and calibrated classical model.
4. If no relevant labelled target exists, use a clearly labelled decision
   support/statistical model and explain why supervised donation prediction
   is not supported by the available data.

## Mandatory data gates

- [ ] Download data only through official Kaggle competition mechanisms.
- [ ] Do not scrape or query live PetFinder.my services.
- [ ] Record provenance, licence, file hashes, schema and missingness.
- [ ] Inspect the official data dictionary before assigning feature meaning.
- [ ] Exclude direct identifiers and unnecessary sensitive fields.
- [ ] Identify duplicate records, group leakage and time leakage risks.
- [ ] Establish a simple baseline before fitting a more complex model.
- [ ] Split by the correct independent unit (for example animal, campaign,
      shelter or time period) to prevent leakage.
- [ ] Report suitable metrics, uncertainty and error examples.
- [ ] Clearly separate synthetic workflow tests from real-data evaluation.

## Fundraising safeguards

- Prototype contributions are simulations only.
- No real donation is accepted or transferred by this challenge prototype.
- Every campaign must show the beneficiary, stated need, target, evidence,
  campaign status and a clear disclaimer where information is unverified.
- The system must not invent veterinary bills, shelter identities, impact
  claims, donor counts or fundraising outcomes.
- Abuse controls should include input validation, duplicate/rate limits,
  suspicious activity flags and human review; a model score alone must not
  accuse a person of fraud.

## Acceptance gates

A model is not product-ready until it is reproducible, compared with a
baseline, evaluated on held-out data, connected to fresh-input predictions,
and accompanied by limitations and cost measurements.
