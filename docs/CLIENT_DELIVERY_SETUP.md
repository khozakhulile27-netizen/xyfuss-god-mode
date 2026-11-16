# Xyfuss customer delivery setup

## What this feature does

Customer requests can explicitly authorise Xyfuss to email completed work to the email address supplied with that request. Consent is recorded against the generated opportunity ID. Supplying an email address alone does not grant consent.

The work lifecycle only attempts email delivery after the delivery verifier returns `verified: true` for the same opportunity. It only reports `sent_to_customer` after the SMTP server accepts the message. SMTP acceptance is not proof that the message reached the customer's inbox.

## Required runtime configuration

Set these environment variables in the actual Xyfuss runtime:

- `XYFUSS_SMTP_HOST`: SMTP server hostname.
- `XYFUSS_SMTP_PORT`: SMTP port (465 for implicit SSL; other configured ports use STARTTLS).
- `XYFUSS_SMTP_USERNAME`: SMTP login username.
- `XYFUSS_SMTP_PASSWORD`: SMTP password or provider app password.
- `XYFUSS_EMAIL_FROM`: optional sender address; defaults to the SMTP username.
- `XYFUSS_DELIVERY_OUTPUT_DIRS`: one or more approved output directories, separated by the operating system path separator.

Never commit SMTP credentials to Git. Store them as deployment secrets. Do not put customer uploads, temporary files, or arbitrary user-controlled directories in the approved output allowlist.

## Customer consent

The public request form includes an optional checkbox authorising email delivery of completed work to the supplied email address. It is unchecked by default. The endpoint accepts only a JSON boolean for `authorize_email_delivery`; absent or false means no delivery consent.

Consent authorises email delivery only. It does not authorise Xyfuss to accept a paid contract, spend money, make payments, contact third parties, or change legal terms.

## Lifecycle outcomes

- `verified_ready_for_delivery`: verification passed, but no delivery service is configured.
- `delivery_blocked`: consent, file allowlist, verification, or SMTP configuration requirements were not met.
- `delivery_failed`: the SMTP transport failed.
- `sent_to_customer`: the SMTP server accepted the email. This is not a mailbox receipt.

The system must not label a work item as customer-delivered merely because its files passed verification.

## Safe deployment test

1. Configure secrets and an approved output directory in a non-production runtime.
2. Use a controlled test email address owned by the operator.
3. Submit a test request with the consent checkbox explicitly selected.
4. Execute only a supported, low-risk test job through the existing approval process.
5. Confirm the output files are inside the approved directory and the verifier passes.
6. Confirm the SMTP provider accepted the message and inspect the test mailbox.
7. Confirm the audit/opportunity record contains the correct order ID and delivery result.
8. Disable or remove the test credentials before production unless the operator intentionally configures production email.

Do not enable real customer delivery until the runtime configuration and controlled test are complete.
