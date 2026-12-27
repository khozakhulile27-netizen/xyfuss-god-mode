# Employment Network Foundation

## Scope
The first release adds a local, auditable data foundation for job-seeker consent,
candidate profiles, vacancy/application tracking, and employer-funded placement
records. It is deliberately separate from the existing work execution lifecycle.

## Safety and operating boundaries
- Job seekers are never charged a placement fee by this module.
- Explicit consent is required before a profile is stored; withdrawal blocks
  further application tracking updates.
- Application submission requires an explicit candidate approval flag.
- A placement record requires an offer/hired state, owner-reported employer
  confirmation, an agreed employer fee, and an evidence reference. These are
  recorded claims, not independently verified employer statements.
- A recorded fee is only `agreed_unpaid`; this module does not invoice, collect,
  or claim that money has been received. Employer identity, agreement and
  placement evidence remain owner-reported and unverified.
- The module does not apply for jobs, contact employers, scrape websites,
  validate legal compliance, or establish that a vacancy is genuine.
- Store only necessary contact/profile information. Do not store ID numbers,
  bank details, passwords, or raw identity documents in this registry.

## Legal launch gate
Before operating as a South African private employment agency, obtain legal
advice and complete any required registration and POPIA compliance work.
