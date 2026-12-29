import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_manifest import validate_manifest
from media_qc import parse_srt

def valid():
    return {
        "project": {"id": "unit-test", "mode": "educational", "target_seconds": 8, "platform": "example", "timezone": "Asia/Shanghai"},
        "claims": [{"id": "c1", "kind": "calculation", "claim": "2 + 3 = 5", "status": "verified", "evidence": "python -c 'assert 2 + 3 == 5'", "checked_at": "2026-01-01T08:00:00+08:00"}],
        "assets": [{"id": "visual", "kind": "visual", "origin": "original generated vector geometry", "rights": "original", "scope": "public", "attribution": "Own drawing"}],
        "scenes": [{"id": "hook", "start": 0, "end": 3, "claims": ["c1"], "assets": ["visual"]}, {"id": "demo", "start": 3, "end": 8, "claims": [], "assets": ["visual"]}],
        "export": {"filename": "final.mp4", "sha256": "a" * 64, "width": 1920, "height": 1080, "fps": 30, "subtitles": "burned-in"},
        "qa": {"full_decode_pass": True, "visual_review_pass": True, "audio_review_pass": True, "subtitle_review_pass": True, "content_review_pass": True, "cover_review_pass": True},
        "publication": {"title": "Original educational video", "topics": ["education"], "visibility": "public", "scheduled_at": "2026-01-02T20:30:00+08:00", "ai_disclosure": "declared", "target": "example creator account", "status": "prepared", "publish_mode": "scheduled", "covers": [{"kind": "horizontal", "filename": "original-cover.png", "sha256": "b" * 64}], "chapters": [], "approved_at": "2026-01-01T10:00:00+08:00", "approved_fingerprint": None}
    }

class ManifestTest(unittest.TestCase):
    def test_valid_review(self):
        errors, warnings = validate_manifest(valid(), "review")
        self.assertEqual(errors, [])
    def test_unverified_claim_blocks_review(self):
        m = valid(); m["claims"][0]["status"] = "unverified"
        self.assertTrue(validate_manifest(m, "review")[0])
    def test_external_evidence_must_have_source(self):
        m = valid(); m["claims"][0]["kind"] = "external"
        self.assertTrue(validate_manifest(m, "review")[0])
    def test_unknown_asset_rights_blocks_review(self):
        m = valid(); m["assets"][0]["rights"] = "unknown"
        self.assertTrue(validate_manifest(m, "review")[0])
    def test_asset_scope_private_blocks_public(self):
        m = valid(); m["assets"][0]["scope"] = "private-review"
        self.assertTrue(validate_manifest(m, "publish")[0])
    def test_missing_asset_reference_blocks_review(self):
        m = valid(); m["scenes"][1]["assets"] = ["missing"]
        self.assertTrue(validate_manifest(m, "review")[0])
    def test_gap_and_overlap_are_rejected(self):
        for s in (2, 4):
            m = valid(); m["scenes"][1]["start"] = s
            self.assertTrue(validate_manifest(m, "review")[0])
    def test_missing_approval_blocks_publish(self):
        self.assertTrue(validate_manifest(valid(), "publish")[0])
    def test_matching_approval_allows_manifest_publish_gate(self):
        from validate_manifest import fingerprint
        m = valid(); m["publication"]["approved_fingerprint"] = fingerprint(m)
        self.assertEqual(validate_manifest(m, "publish")[0], [])
    def test_changed_title_invalidates_approval(self):
        from validate_manifest import fingerprint
        m = valid(); m["publication"]["approved_fingerprint"] = fingerprint(m)
        m["publication"]["title"] = "Changed"
        self.assertTrue(validate_manifest(m, "publish")[0])
    def test_cover_metadata_required(self):
        from validate_manifest import fingerprint
        m = valid(); m["publication"]["covers"] = []
        m["publication"]["approved_fingerprint"] = fingerprint(m)
        self.assertTrue(validate_manifest(m, "publish")[0])
    def test_invalid_schedule_mode_blocks_publish(self):
        from validate_manifest import fingerprint
        m = valid(); m["publication"]["publish_mode"] = "instant"
        m["publication"]["approved_fingerprint"] = fingerprint(m)
        self.assertTrue(validate_manifest(m, "publish")[0])
    def test_changed_cover_invalidates_approval(self):
        from validate_manifest import fingerprint
        m = valid(); m["publication"]["approved_fingerprint"] = fingerprint(m)
        m["publication"]["covers"][0]["sha256"] = "c" * 64
        self.assertTrue(validate_manifest(m, "publish")[0])
    def test_qa_failure_blocks_publish(self):
        from validate_manifest import fingerprint
        m = valid(); m["publication"]["approved_fingerprint"] = fingerprint(m)
        m["qa"]["full_decode_pass"] = False
        self.assertTrue(validate_manifest(m, "publish")[0])

class SrtTest(unittest.TestCase):
    def test_valid_cues(self):
        cue = "1\n00:00:00,000 --> 00:00:02,100\nHello\n\n2\n00:00:02,100 --> 00:00:03,000\nWorld\n"
        self.assertEqual(parse_srt(cue), [(0.0, 2.1), (2.1, 3.0)])
    def test_overlap(self):
        cue = "1\n00:00:00,000 --> 00:00:02,000\nA\n\n2\n00:00:01,500 --> 00:00:03,000\nB"
        with self.assertRaises(ValueError): parse_srt(cue)
    def test_invalid_or_empty(self):
        for cue in ("", "1\n00:00:03,000 --> 00:00:02,000\nA", "no timecodes"):
            with self.assertRaises(ValueError): parse_srt(cue)
if __name__ == "__main__":
    unittest.main()

