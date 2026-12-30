"""Evidence contract for the four independent passes of a paper review.

Recorded sessions and human rulings are attestations. The gate verifies the
record and artifact bindings, never the identity or independence of reviewers.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROLES = ("reader", "judge", "verifier", "challenger")
SERIOUS = ("major", "critical")


def _distinct(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate evidence field")
        result[key] = value
    return result


def snapshot(path: Path) -> tuple[str, dict]:
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_distinct)
    except (OSError, ValueError):
        return "", {}
    if not isinstance(data, dict):
        return "", {}
    return hashlib.sha256(raw).hexdigest(), data


def serious_ids(data):
    findings = data.get("findings")
    if not isinstance(findings, dict):
        return set()
    return {key for key, item in findings.items()
            if isinstance(item, dict) and item.get("severity") in SERIOUS}


def _filled(item, *keys):
    return isinstance(item, dict) and all(
        isinstance(item.get(k), str) and item[k].strip()
        and not item[k].strip().startswith(("[", "<")) for k in keys
    )


def validate(data, pdf_sha, pages, prior):
    roles, findings = data.get("roles"), data.get("findings")
    if not isinstance(roles, dict) or set(roles) != set(ROLES) or not isinstance(findings, dict):
        yield "Expected four roles (reader, judge, verifier, challenger) and a findings object."
        return
    sessions, cited = set(), set()
    for role in ROLES:
        record = roles[role]
        if not _filled(record, "session", "evidence"):
            yield f"{role}: record a fresh session and its independent evidence."
            continue
        session = record["session"].strip().casefold()
        if session in sessions:
            yield f"{role}: session reused across blind roles."
        sessions.add(session)
        if role != "reader" and record.get("paper_sha256") != pdf_sha:
            yield f"{role}: this pass is not bound to the current PDF."
        ids = record.get("finding_ids")
        if not isinstance(ids, list) or any(not isinstance(k, str) or not k.strip() for k in ids):
            yield f"{role}: list the finding IDs, even if empty."
        else:
            cited.update(ids)
    for key in sorted(cited ^ findings.keys()):
        yield f"{key}: finding and role references disagree."
    for key in sorted(prior - serious_ids(data)):
        yield f"{key}: historical serious finding missing or downgraded. Retain it and record closure."

    for key, item in findings.items():
        if not key.strip() or not _filled(item, "evidence", "fix"):
            yield f"{key}: provide an ID, page evidence and repair."
            continue
        page, severity, state = item.get("page"), item.get("severity"), item.get("state")
        if type(page) is not int or page < 1 or not pages or page > pages:
            yield f"{key}: give a physical page in the current PDF."
        if severity not in (*SERIOUS, "minor") or state not in ("open", "fixed", "dismissed"):
            yield f"{key}: invalid severity or state."
        if type(item.get("disputed")) is not bool:
            yield f"{key}: mark disputed true or false."
        if state == "open":
            if severity in SERIOUS or item.get("disputed"):
                yield f"{key} p.{page}: unresolved {severity} finding. {item['evidence']}"
            continue
        retest = item.get("retest")
        if (not _filled(retest, "reviewer", "result") or retest.get("paper_sha256") != pdf_sha
                or retest.get("passed") is not True):
            yield f"{key}: need a passing, documented recheck on the current PDF."
        if item.get("disputed") or state == "dismissed":
            decision = item.get("ruling")
            if not _filled(decision, "teammate", "reason") or decision.get("independent") is not True:
                yield f"{key}: record the other teammate's independent ruling and reason."
