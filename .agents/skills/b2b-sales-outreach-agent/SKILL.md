---
name: b2b-sales-outreach-agent
description: "Run safe, auditable B2B sales outreach, lead generation, prospecting, customer acquisition (拓客), public business email discovery, CRM enrichment, lead qualification, scoring, deduplication, personalized cold email generation, automated email campaigns, approval-gated sending, delivery tracking, and retry workflows. Use when a user or AI agent asks to find qualified companies, collect public B2B emails, build a sales lead list, prepare or send cold emails, automate outbound sales, enrich a CRM, continue a campaign, or report outreach status."
---

# B2B Sales Outreach Agent

Run B2B sales prospecting, lead-generation, customer-acquisition, CRM enrichment, and cold-email automation workflows through an auditable state machine. Keep organization data and credentials outside this skill.

## Resolve the runtime

1. Look for a project-specific executable and organization config first.
2. If none exists, use `scripts/outreach.py` for local initialization, validation, preview generation, and status inspection.
3. Treat provider adapters as private deployment configuration. Read `references/adapter-contract.md` before adding or invoking one.

Do not copy private configuration, real lead data, credentials, sender identities, or delivery ledgers into this skill.

## Select the operation

- For “start a run,” initialize a new manual run and stop before external writes.
- For “research,” use only permitted public sources and preserve evidence URLs. Never guess or derive a private email address.
- For “validate,” check the full batch locally before any CRM operation.
- For “preview,” render the manifest and email bodies without sending.
- For “write” or “send,” perform a dry run first, show the exact counts and targets, and require explicit confirmation in the current conversation before the external action.
- For “continue” or “retry,” read the ledger and skip every item with a successful idempotency marker.
- For “status,” read artifacts only. Do not mutate the run.
- For “cancel,” stop immediately and leave unsent/unwritten items untouched.

## Enforce the workflow

Use this sequence unless the user explicitly requests a read-only subset:

1. Load and validate the organization config.
2. Initialize a run with a unique batch identifier.
3. Export historical dedupe keys through the configured adapter.
4. Research public candidates and retain the required evidence.
5. Build a payload and validate quotas, fields, scores, domains, names, and primary email uniqueness.
6. Produce a CRM write plan. Require confirmation before executing it.
7. Read the written batch back and verify the exact result.
8. Render a campaign manifest and preview all routing decisions.
9. Produce a send plan. Require confirmation before executing it.
10. Update contact state only for explicitly accepted delivery states.
11. Persist the ledger, mark the run complete, and prepare an idempotent notification.

Never let a later diagnostic command regress a completed run to an earlier state.

## Use the bundled script

Resolve paths relative to this skill directory.

```bash
python3 scripts/outreach.py --config /path/to/organization.json check-config
python3 scripts/outreach.py --config /path/to/organization.json init-run --run-dir /path/to/run --batch batch-id
python3 scripts/outreach.py --config /path/to/organization.json validate --payload /path/to/payload.json --batch batch-id
python3 scripts/outreach.py --config /path/to/organization.json prepare --records /path/to/records.json --batch batch-id --output-dir /path/to/campaign
python3 scripts/outreach.py --config /path/to/organization.json status --run-dir /path/to/run
```

The bundled script intentionally performs no CRM write and no email send. Execute those actions only through an installed adapter that satisfies the adapter contract and the confirmation gates above.

## Onboard an organization

1. Copy `assets/starter/` outside the skill into a private working directory.
2. Replace all example values and segments.
3. Keep credentials in an ignored environment file or secret manager.
4. Keep template approval false until a human reviews the rendered output.
5. Run `check-config`, then validate a synthetic payload.
6. Read `references/configuration.md` for the field contract.
7. Read `references/release-safety.md` before publishing or sharing a fork.

## Report clearly

Always distinguish:

- discovered candidates;
- qualified leads;
- CRM records created;
- messages accepted into a normal delivery flow;
- failures and skipped items;
- follow-up state updates;
- asynchronous bounces or replies that still require monitoring.

Do not describe “accepted” as final delivery.
