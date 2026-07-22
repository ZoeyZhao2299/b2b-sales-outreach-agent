# Contributing

Keep contributions vendor-neutral and safe for public release.

1. Use synthetic `.example`, `.test`, or `.invalid` identities only.
2. Keep organization configuration, credentials, lead data, rendered campaigns, and delivery records outside this repository.
3. Leave new templates unapproved by default.
4. Add or update deterministic tests for behavior changes.
5. Run `python3 -m unittest discover -s tests -v` and `python3 scripts/audit_public_release.py .` before opening a pull request.

Do not submit provider credentials, organization-specific adapters, proprietary campaign copy, or real contact information, even in an issue or pull-request description.
