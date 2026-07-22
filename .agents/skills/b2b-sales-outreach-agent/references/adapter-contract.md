# Provider adapter contract

Read this reference before implementing CRM, mail, or notification integrations.

## CRM adapter

Implement these capabilities:

1. List live field names.
2. Page through all historical records.
3. Filter records by batch.
4. Create at most the provider batch limit per request.
5. Update one or more records by stable record ID.

All methods must return structured data and provider request IDs. Never log credentials.

Before create:

- verify live required fields;
- project the payload onto existing fields without recreating deleted fields;
- deduplicate historical and batch data by normalized domain, normalized name, and every public email;
- persist a dry-run write plan;
- require current-turn confirmation.

After create, read the batch back and verify counts, quotas, public-email coverage, and unique primary emails.

## Mail adapter

Implement:

1. Submit one rendered message.
2. Return a stable message ID or an explicit failure.
3. Query provider send state.
4. Distinguish accepted, blocked, failed, bounced, and unknown states.

Use an idempotency ledger keyed by CRM record ID and primary email. On retry, skip entries with a message ID in an accepted state.

Do not update a CRM record to contacted when the message is blocked, rejected, bounced, unknown, or missing a stable message ID.

## Notification adapter

Accept a deterministic idempotency key. Report created records, segment counts, priority counts, accepted/failed/skipped messages, CRM update results, inaccessible sources, shortfalls, and manual-review items.

## Confirmation boundary

An adapter may perform read-only checks without confirmation. It must require explicit current-turn confirmation for CRM writes, sends, notifications, deletes, schema changes, or credential changes.
