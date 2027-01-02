"""Real CLI, deterministic capture fixtures. D3D12 itself is not executed."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = Path(os.environ.get("D3D12_SKILL_CLI", ROOT / "tools" / "d3d12.py"))
PREFIX = "D3D12_MESSAGE_ID_FEATURE_RESTRICTION_"


def run(command, data):
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "capture.txt"
        file.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        p = subprocess.run([sys.executable, str(CLI), command, str(file)],
                           capture_output=True, text=True, check=False)
        return p.returncode, json.loads(p.stdout)


def profile(backend="hardware", available=False, **kwargs):
    return dict(backend=backend, features={"EnhancedBarriers": {
        "query": "D3D12_FEATURE_D3D12_OPTIONS12", "field": "EnhancedBarriersSupported",
        "available": available, "hresult": "S_OK"}}, **kwargs)


class CaptureReview(unittest.TestCase):
    def test_log_question_via_skill_entry(self):
        response = subprocess.check_output([sys.executable, str(CLI), "route", "D3D12 InfoQueue returns DXGI_ERROR_UNSUPPORTED"])
        self.assertEqual(json.loads(response)["route"], "diagnosis")

    def test_profile_question_via_skill_entry(self):
        response = subprocess.check_output([sys.executable, str(CLI), "route", "采集受限设备的能力"])
        self.assertEqual(json.loads(response)["route"], "api")

    def row(self, p):
        rc, result = run("advise", p)
        self.assertEqual(rc, 0)
        return next(r for r in result["features"] if r["feature"] == "EnhancedBarriers")

    def test_restricted_feature_off_not_native_unsupported(self):
        row = self.row(profile(restrictionFlag=True))
        self.assertEqual((row["capability"], row.get("nativeCapability"), row["path"]),
                         ("UNSUPPORTED", "UNKNOWN", "fallback"))

    def test_missing_flag_not_unrestricted(self):
        self.assertEqual(self.row(profile()).get("nativeCapability"), "UNKNOWN")

    def test_unrestricted_hardware_report(self):
        self.assertEqual(self.row(profile(restrictionFlag=False)).get("nativeCapability"), "UNSUPPORTED")

    def test_warp_not_hardware(self):
        self.assertEqual(self.row(profile("warp", True, restrictionFlag=False)).get("nativeCapability"), "UNKNOWN")

    def test_failed_query_never_native(self):
        p = profile(restrictionFlag=False)
        p["features"]["EnhancedBarriers"]["hresult"] = "E_FAIL"
        self.assertEqual(self.row(p).get("nativeCapability"), "UNKNOWN")

    def test_malformed_flag_not_truthy(self):
        self.assertEqual(run("advise", profile(restrictionFlag="false"))[0], 1)

    def test_order_repeated_message(self):
        names = [PREFIX + s for s in ("NOT_APPLIED", "ABOVE_NATIVE", "NOT_APPLIED")]
        _, out = run("diagnose", "\n".join(names))
        self.assertEqual(out["messages"][0]["name"], names[0])
        self.assertEqual(out["messages"][0]["count"], 2)

    def test_restriction_case_distinctions(self):
        ids = {"INVALID": ("ERROR", "INVALID_INPUT"), "ABOVE_NATIVE": ("WARNING", "NATIVE_VALUE_RETAINED"),
               "NOT_APPLIED": ("ERROR", "RESTRICTION_NOT_APPLIED")}
        _, out = run("diagnose", " ".join(PREFIX+k for k in ids))
        for row in out["messages"]:
            severity, meaning = ids[row["name"][len(PREFIX):]]
            self.assertEqual(row.get("specHint"), {"severity": severity, "meaning": meaning})
            self.assertFalse(row["indexed"])
            self.assertIsNone(row["value"])
        self.assertEqual(out["rootCause"], "UNKNOWN")

    def test_hresult_only_not_attributed(self):
        _, out = run("diagnose", "CreateDevice -> DXGI_ERROR_UNSUPPORTED")
        self.assertEqual((out["messages"], out["rootCause"]), ([], "UNKNOWN"))

    def test_unknown_name_not_promoted(self):
        _, out = run("diagnose", PREFIX + "FUTURE")
        row = out["messages"][0]
        self.assertFalse(row["indexed"])
        self.assertIsNone(row.get("specHint"))


if __name__ == "__main__":
    unittest.main()
