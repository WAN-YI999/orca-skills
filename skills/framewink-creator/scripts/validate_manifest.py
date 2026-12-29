#!/usr/bin/env python3
"""Offline consistency gate. It neither verifies truth/rights nor publishes anything."""
import argparse
import hashlib
import json
import math
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

QA_FIELDS = ("full_decode_pass", "visual_review_pass", "audio_review_pass",
             "subtitle_review_pass", "content_review_pass", "cover_review_pass")
PUBLISH_FIELDS = ("target", "title", "topics", "visibility", "scheduled_at",
                  "ai_disclosure", "covers", "chapters", "publish_mode")
KNOWN_RIGHTS = {"original", "licensed", "public-domain", "authorized"}
KNOWN_SCOPE = {"public", "commercial", "private-review"}

def nonempty(v):
    return isinstance(v, str) and bool(v.strip())

def finite(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)

def datetime_with_zone(v):
    if not nonempty(v): return False
    try:
        return datetime.fromisoformat(v.replace("Z", "+00:00")).utcoffset() is not None
    except ValueError: return False

def public_url(value):
    if not nonempty(value): return False
    try:
        parts = urlsplit(value)
        return parts.scheme == "https" and bool(parts.hostname) and not parts.username and not parts.password
    except ValueError: return False

def fingerprint(m):
    """Bind the media hash + editable publish settings to a specific review."""
    pub = m.get("publication", {})
    media = m.get("export", {})
    payload = {"project": m.get("project", {}).get("id"), "file": media.get("filename"),
               "sha256": media.get("sha256"), "publication": {k: pub.get(k) for k in PUBLISH_FIELDS}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()

def validate_manifest(m, stage="draft"):
    errors, warnings = [], []
    if stage not in {"draft", "review", "publish"}:
        return ["unknown stage"], []
    review = stage in {"review", "publish"}
    if not isinstance(m, dict): return ["manifest must be an object"], []
    def section(key, expected):
        value = m.get(key)
        if not isinstance(value, expected):
            errors.append(f"{key} must be {expected.__name__}")
            return expected()
        return value
    def need(message):
        (errors if review else warnings).append(message)
    def index(rows, kind):
        result = {}
        for i, row in enumerate(rows):
            if not isinstance(row, dict) or not nonempty(row.get("id")):
                errors.append(f"{kind}[{i}] missing string id")
                continue
            k = row["id"]
            if k in result: errors.append(f"duplicate {kind} id {k}")
            result[k] = row
        return result

    project = section("project", dict)
    claims = index(section("claims", list), "claim")
    assets = index(section("assets", list), "asset")
    scenes = index(section("scenes", list), "scene")
    export = section("export", dict)
    qa = section("qa", dict)
    pub = section("publication", dict)

    if not nonempty(project.get("id")): errors.append("project.id missing")
    secs = project.get("target_seconds")
    if not finite(secs) or secs <= 0:
        errors.append("project.target_seconds must be positive finite seconds")
        secs = None
    if not scenes: errors.append("at least one scene is required")
    for k, c in claims.items():
        if not nonempty(c.get("claim")): errors.append(f"claim {k}: missing text")
        if c.get("status") != "verified": need(f"claim {k}: not verified")
        if not datetime_with_zone(c.get("checked_at")): need(f"claim {k}: missing check timestamp with timezone")
        if c.get("kind") == "external":
            if not public_url(c.get("source_url")): need(f"claim {k}: missing clear HTTPS original source URL")
            if not nonempty(c.get("source_date")): need(f"claim {k}: missing source/event date")
        elif c.get("kind") != "calculation":
            need(f"claim {k}: unsupported evidence kind (external/calculation)")
        if not nonempty(c.get("evidence")): need(f"claim {k}: missing evidence or reproducible check")
    for k, a in assets.items():
        if not nonempty(a.get("origin")) or not nonempty(a.get("kind")):
            need(f"asset {k}: missing provenance or kind")
        if a.get("rights") not in KNOWN_RIGHTS: need(f"asset {k}: rights unresolved")
        if a.get("scope") not in KNOWN_SCOPE: need(f"asset {k}: scope unresolved")
        if a.get("rights") in {"licensed","authorized","public-domain"} and not nonempty(a.get("permission_evidence")):
            need(f"asset {k}: missing permission/rights evidence")
        if not nonempty(a.get("attribution")): need(f"asset {k}: missing attribution")
        if stage == "publish" and a.get("scope") not in {"public", "commercial"}:
            errors.append(f"asset {k}: private-review scope is not external platform authorization")
    prev = 0.0
    for k, row in scenes.items():
        start, end = row.get("start"), row.get("end")
        if not finite(start) or not finite(end) or end <= start:
            errors.append(f"scene {k}: invalid start/end")
            continue
        if abs(start - prev) > 1e-3:
            errors.append(f"scene {k}: gap/overlap or not ordered; expected {prev:.3f}, got {start:.3f}")
        prev = end
        for field, lookup in (("claims", claims), ("assets", assets)):
            refs = row.get(field)
            if not isinstance(refs, list) or any(not isinstance(x, str) for x in refs):
                errors.append(f"scene {k}: invalid {field} list")
                continue
            for item in refs:
                if item not in lookup: errors.append(f"scene {k}: missing {field} reference {item}")
    if secs is not None and scenes and abs(prev - secs) > 1e-3:
        errors.append(f"timeline ends at {prev:.3f}s, expected {secs:.3f}s")
    if stage == "publish":
        for key in QA_FIELDS:
            if qa.get(key) is not True: errors.append(f"qa.{key} not true")
        if not nonempty(export.get("filename")) or not re.fullmatch(r"[0-9a-f]{64}", str(export.get("sha256", ""))):
            errors.append("export filename and SHA256 required")
        for key in ("width","height","fps"):
            if not finite(export.get(key)) or export[key] <= 0: errors.append(f"export.{key} invalid")
        for key in ("target", "title"):
            if not nonempty(pub.get(key)): errors.append(f"publication.{key} missing")
        if pub.get("visibility") not in {"public", "private", "unlisted", "friends"}:
            errors.append("publication.visibility missing or unknown")
        if pub.get("ai_disclosure") not in {"declared", "not-applicable"}:
            errors.append("publication.ai_disclosure unreviewed")
        if not isinstance(pub.get("topics"), list) or not all(nonempty(t) for t in pub.get("topics", [])):
            errors.append("publication.topics not a string list")
        mode = pub.get("publish_mode")
        if mode not in {"instant","scheduled"}:
            errors.append("publication.publish_mode must be instant or scheduled")
        elif mode == "scheduled" and not datetime_with_zone(pub.get("scheduled_at")):
            errors.append("scheduled_at required with timezone for scheduled publication")
        elif mode == "instant" and pub.get("scheduled_at") is not None:
            errors.append("instant mode must not retain stale scheduled_at")
        covers = pub.get("covers")
        if not isinstance(covers, list) or not covers:
            errors.append("publication.covers must record reviewed cover(s)")
        else:
            for i,c in enumerate(covers):
                if (not isinstance(c,dict) or not nonempty(c.get("kind")) or not nonempty(c.get("filename"))
                        or not re.fullmatch(r"[0-9a-f]{64}", str(c.get("sha256","")))):
                    errors.append(f"publication.covers[{i}] missing kind filename or hash")
        if not isinstance(pub.get("chapters"), list):
            errors.append("publication.chapters must explicitly record chapters or []")
        if not datetime_with_zone(pub.get("approved_at")):
            errors.append("publication.approved_at missing (human confirmation first)")
        if pub.get("approved_fingerprint") != fingerprint(m):
            errors.append("publication approval absent or changed; obtain fresh human confirmation")
        if pub.get("status") != "prepared":
            errors.append("publication.status must be prepared before submission")
    return errors, warnings

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("--stage", choices=("draft","review","publish"), default="draft")
    ap.add_argument("--fingerprint", action="store_true", help="Show current config signature (not authorization)")
    args = ap.parse_args()
    try:
        m = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        ap.error(str(e))
    errors, warnings = validate_manifest(m, args.stage)
    if args.fingerprint and isinstance(m, dict):
        print("configuration_fingerprint:", fingerprint(m))
    for w in warnings: print("WARN:", w)
    for e in errors: print("ERROR:", e)
    print(f"stage={args.stage}: {len(errors)} error(s), {len(warnings)} warning(s)")
    if not errors: print("Consistency check only. Verify facts, rights, media and human approval separately.")
    return bool(errors)

if __name__ == "__main__":
    raise SystemExit(main())
