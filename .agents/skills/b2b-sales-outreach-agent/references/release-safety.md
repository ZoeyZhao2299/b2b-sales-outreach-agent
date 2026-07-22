# Public release safety

Read this reference before publishing a skill, repository, fork, archive, or example bundle.

## Exclude

- environment files and secret-manager exports;
- access tokens, table IDs, user IDs, chat IDs, message IDs, mailbox IDs, webhook URLs;
- organization names, sender identities, private domains, customer-specific segments;
- real leads, public-contact exports, candidate lists, CRM records;
- rendered messages, send manifests, delivery ledgers, bounce data, replies;
- run status files, logs, screenshots, temporary browser data;
- proprietary templates, case-study URLs, and approved campaign copy.

## Include

- abstract canonical fields;
- synthetic `.example`, `.test`, or `.invalid` data;
- unapproved generic templates;
- `.env.example` containing variable names only;
- adapter interfaces without credentials;
- deterministic tests and the release-audit script.

## Audit

Run the repository audit before every public push:

```bash
python3 scripts/audit_public_release.py .
```

Inspect every reported file. Do not suppress a finding until the value is proven synthetic and the scanner is updated with a narrow exception.
