# Configuration contract

Read this reference when creating or changing an organization profile.

## Required sections

`organization`

- `id`: stable, non-secret identifier.
- `timezone`: IANA timezone.

`policy`

- `total`: exact batch size.
- `segments`: object mapping segment names to exact quotas.
- `required_field_keys`: canonical fields required in every payload.
- `nonempty_field_keys`: canonical fields that cannot be empty.
- `forbidden_fields`: physical CRM fields that must never appear.
- `require_public_email`: reject records without a public business email.
- `email_contact_type`: contact-type value required when an email is present.
- `blocked_email_locals`: reject non-contact mailboxes such as `noreply`.
- `minimum_evidence_links`: minimum public evidence URLs.
- `contacted_status`: value written only after an accepted send state.
- `scoring.dimensions`: four or more mapped score dimensions, each 1–5.
- `scoring.priority_thresholds`: minimum totals for A and B.

`fields`

Map canonical keys to physical CRM field names. The bundled runtime understands:

- `name`, `tags`, `segment`, `category`, `subcategory`, `country`, `website`
- `entity_evidence`, `public_contact`, `contact_type`
- `evidence_1`, `evidence_2`, `first_seen`, `last_verified`
- `independence_score`, `market_score`, `reachability_score`, `activity_score`
- `total_score`, `priority`, `followup_status`, `dedupe_key`, `batch`

`templates`

- `registry`: path relative to the organization config.

## Payload format

```json
{
  "fields": ["Company Name", "Segment", "Website"],
  "rows": [
    ["Example Alpha", "Segment A", "https://alpha.example"]
  ]
}
```

Every row must have the same length as `fields`. Use the mapped physical field names, not canonical keys.

The bundled validator confirms email syntax, public-contact presence, contact type, and batch-level uniqueness. It cannot prove mailbox ownership or final deliverability. A production adapter may add DNS or consent-compliant verification, but must never guess, derive, or purchase private addresses.

## Records format

Campaign preparation accepts the same `fields` and `rows` plus an optional `record_id_list`. If IDs are absent, the preview runtime generates deterministic local IDs. A production adapter must replace them with CRM record IDs before sending.

## Template registry

Keep templates unapproved by default.

```json
{
  "default_template": {
    "id": "generic",
    "approved": false,
    "subject": "An idea for {{COMPANY_NAME}}",
    "file": "templates/generic.html",
    "variables": {"CTA": "Reply YES"}
  },
  "groups": {
    "Segment A": {"approved": false}
  }
}
```

Merge group overrides onto the default template. Resolve template files relative to the registry file. Reject unresolved variables.
