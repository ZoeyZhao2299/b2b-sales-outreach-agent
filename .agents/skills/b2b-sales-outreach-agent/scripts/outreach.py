#!/usr/bin/env python3
"""Vendor-neutral, side-effect-free runtime for the B2B Sales Outreach Agent skill."""

import argparse
import hashlib
import html
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
VARIABLE_RE = re.compile(r"\{\{([A-Z0-9_]+)\}\}")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def scalar(value):
    return value[0] if isinstance(value, list) and value else value


def normalize_name(value):
    return re.sub(r"[^a-z0-9]+", "", str(value or "").casefold())


def normalize_domain(value):
    text = str(value or "").strip()
    parsed = urlparse(text if "://" in text else "https://" + text)
    host = (parsed.hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def now_iso():
    return datetime.now().astimezone().isoformat()


def validate_config(config, config_path):
    errors = []
    for section in ("organization", "policy", "fields", "templates"):
        if not isinstance(config.get(section), dict):
            errors.append(f"missing object: {section}")
    if errors:
        return errors
    policy = config["policy"]
    if sum(int(value) for value in policy.get("segments", {}).values()) != int(policy.get("total", -1)):
        errors.append("policy.total must equal the sum of policy.segments")
    fields = config["fields"]
    required = set(policy.get("required_field_keys", []))
    if required - set(fields):
        errors.append("missing field mappings: " + ", ".join(sorted(required - set(fields))))
    registry_path = (Path(config_path).resolve().parent / config["templates"].get("registry", "")).resolve()
    if not registry_path.exists():
        errors.append(f"template registry not found: {registry_path}")
    return errors


def validate_payload(config, payload, batch):
    errors = []
    fields, rows = payload.get("fields", []), payload.get("rows", [])
    policy, mapping = config["policy"], config["fields"]
    forbidden = set(policy.get("forbidden_fields", []))
    if forbidden.intersection(fields):
        errors.append("forbidden fields present: " + ", ".join(sorted(forbidden.intersection(fields))))
    required_fields = [mapping[key] for key in policy.get("required_field_keys", [])]
    missing = [field for field in required_fields if field not in fields]
    if missing:
        return ["missing fields: " + ", ".join(missing)]
    if len(rows) != policy["total"]:
        errors.append(f"expected {policy['total']} rows, got {len(rows)}")
    index = {field: position for position, field in enumerate(fields)}
    groups, names, domains, emails = Counter(), [], [], []
    nonempty = [mapping[key] for key in policy.get("nonempty_field_keys", [])]
    dimensions = policy["scoring"]["dimensions"]
    thresholds = policy["scoring"]["priority_thresholds"]
    for number, row in enumerate(rows, start=1):
        if len(row) != len(fields):
            errors.append(f"row {number}: field count mismatch")
            continue
        value = lambda key: row[index[mapping[key]]]
        group = str(scalar(value("segment")) or "")
        groups[group] += 1
        for field in nonempty:
            if row[index[field]] in (None, "", []):
                errors.append(f"row {number}: empty {field}")
        names.append(normalize_name(scalar(value("name"))))
        domain = normalize_domain(scalar(value("website")))
        domains.append(domain)
        if not domain:
            errors.append(f"row {number}: invalid website")
        found = list(dict.fromkeys(email.lower() for email in EMAIL_RE.findall(str(value("public_contact") or ""))))
        if policy.get("require_public_email", True) and not found:
            errors.append(f"row {number}: public business email required")
        contact_types = value("contact_type")
        contact_types = contact_types if isinstance(contact_types, list) else [contact_types]
        expected_contact_type = str(policy.get("email_contact_type", "Email")).casefold()
        if found and expected_contact_type not in {str(item).casefold() for item in contact_types}:
            errors.append(f"row {number}: contact type must include {policy.get('email_contact_type', 'Email')}")
        blocked_locals = {str(item).casefold() for item in policy.get("blocked_email_locals", [])}
        for email in found:
            if email.split("@", 1)[0].casefold() in blocked_locals:
                errors.append(f"row {number}: blocked non-contact mailbox {email}")
        emails.extend(found)
        evidence = [normalize_domain(scalar(value(key))) for key in ("evidence_1", "evidence_2") if key in mapping]
        if sum(bool(item) for item in evidence) < policy.get("minimum_evidence_links", 2):
            errors.append(f"row {number}: insufficient evidence links")
        scores = [value(key) for key in dimensions]
        if any(not isinstance(score, (int, float)) or not 1 <= score <= 5 for score in scores):
            errors.append(f"row {number}: scores must be 1-5")
        else:
            total = sum(scores)
            if value("total_score") != total:
                errors.append(f"row {number}: total score mismatch")
            priority = "A" if total >= thresholds["A"] else "B" if total >= thresholds["B"] else "C"
            if scalar(value("priority")) != priority:
                errors.append(f"row {number}: priority mismatch")
        if scalar(value("batch")) != batch:
            errors.append(f"row {number}: batch mismatch")
    for group, expected in policy["segments"].items():
        if groups[group] != expected:
            errors.append(f"quota {group}: expected {expected}, got {groups[group]}")
    unknown = sorted(group for group in groups if group not in policy["segments"])
    if unknown:
        errors.append("unknown segments: " + ", ".join(unknown))
    for label, values in (("name", names), ("domain", domains), ("email", emails)):
        duplicates = sorted(value for value, count in Counter(values).items() if value and count > 1)
        if duplicates:
            errors.append(f"duplicate {label}: " + ", ".join(duplicates))
    return errors


def choose_template(registry, group):
    group_config = registry.get("groups", {}).get(group)
    if group_config is None:
        return None
    return {**registry.get("default_template", {}), **group_config}


def render_campaign(config, config_path, records, batch, output_dir):
    errors = validate_payload(config, records, batch)
    if errors:
        raise ValueError("; ".join(errors))
    registry_path = (Path(config_path).resolve().parent / config["templates"]["registry"]).resolve()
    registry = read_json(registry_path)
    output_dir = Path(output_dir).resolve()
    generated = output_dir / "generated"
    generated.mkdir(parents=True, exist_ok=True)
    fields, rows = records["fields"], records["rows"]
    record_ids = records.get("record_id_list") or [f"local-{number:04d}" for number in range(1, len(rows) + 1)]
    index, mapping = {field: position for position, field in enumerate(fields)}, config["fields"]
    entries, seen = [], set()
    for record_id, row in zip(record_ids, rows):
        get = lambda key: row[index[mapping[key]]]
        name = str(scalar(get("name")) or "").strip()
        group = str(scalar(get("segment")) or "").strip()
        email = EMAIL_RE.findall(str(get("public_contact") or ""))[0].lower()
        if email in seen:
            raise ValueError(f"duplicate primary email: {email}")
        seen.add(email)
        template = choose_template(registry, group)
        if not template:
            raise ValueError(f"no template group: {group}")
        if not template.get("approved"):
            raise ValueError(f"template is not approved: {group}")
        source = (registry_path.parent / template["file"]).resolve().read_text(encoding="utf-8")
        body = source.replace("{{COMPANY_NAME}}", html.escape(name, quote=True))
        for key, value in template.get("variables", {}).items():
            body = body.replace("{{" + key + "}}", html.escape(str(value), quote=True))
        unresolved = sorted(set(VARIABLE_RE.findall(body)))
        if unresolved:
            raise ValueError("unresolved template variables: " + ", ".join(unresolved))
        suffix = hashlib.sha256(f"{record_id}:{email}:{batch}".encode()).hexdigest()[:10]
        body_path = generated / f"{record_id}-{suffix}.html"
        body_path.write_text(body, encoding="utf-8")
        entries.append({
            "record_id": record_id, "name": name, "segment": group,
            "template_id": template.get("id", "generic"), "email": email,
            "subject": template["subject"].replace("{{COMPANY_NAME}}", name),
            "body_file": str(body_path),
        })
    manifest = {"batch": batch, "eligible_count": len(entries), "entries": entries, "skipped": []}
    save_json(output_dir / "manifest.json", manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(prog="outreach-skill")
    parser.add_argument("--config", required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check-config")
    init = commands.add_parser("init-run")
    init.add_argument("--run-dir", required=True)
    init.add_argument("--batch", required=True)
    validate = commands.add_parser("validate")
    validate.add_argument("--payload", required=True)
    validate.add_argument("--batch", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--records", required=True)
    prepare.add_argument("--batch", required=True)
    prepare.add_argument("--output-dir", required=True)
    status = commands.add_parser("status")
    status.add_argument("--run-dir", required=True)
    args = parser.parse_args()
    config_path = Path(args.config).resolve()
    config = read_json(config_path)
    config_errors = validate_config(config, config_path)
    if config_errors:
        print(json.dumps({"ok": False, "errors": config_errors}, ensure_ascii=False, indent=2))
        return 2
    if args.command == "check-config":
        result = {"ok": True, "organization": config["organization"]["id"], "total": config["policy"]["total"], "segments": config["policy"]["segments"]}
    elif args.command == "init-run":
        run_dir = Path(args.run_dir).resolve()
        status_path = run_dir / "status.json"
        if status_path.exists() and read_json(status_path).get("status") in {"running", "completed"}:
            raise ValueError("run already active or completed")
        result = {"batch": args.batch, "status": "initialized", "created_at": now_iso()}
        save_json(status_path, result)
    elif args.command == "validate":
        errors = validate_payload(config, read_json(args.payload), args.batch)
        result = {"ok": not errors, "errors": errors}
    elif args.command == "prepare":
        manifest = render_campaign(config, config_path, read_json(args.records), args.batch, args.output_dir)
        result = {"ok": True, "eligible": manifest["eligible_count"], "manifest": str(Path(args.output_dir).resolve() / "manifest.json")}
    else:
        run_dir = Path(args.run_dir).resolve()
        result = {"run_dir": str(run_dir), "status": read_json(run_dir / "status.json") if (run_dir / "status.json").exists() else None}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok", True) else 2


if __name__ == "__main__":
    raise SystemExit(main())
