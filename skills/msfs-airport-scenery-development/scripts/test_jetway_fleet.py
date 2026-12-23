"""Synthetic checks for local aircraft indexing and cache invalidation."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from jetway_fleet import native, scan


CFG = """[WEIGHT_AND_BALANCE]
reference_datum_position=3,1,-2
[CONTACT_POINTS]
point.0=Name:Nose#Properties:1,21,-0.5,-9 ; wheel
point.1=1,-4,3,-10
static_cg_height=11
static_pitch=1.5
[AIRPLANE_GEOMETRY]
wing_span=100 // feet
fuselage_length=123
[INTERACTIVE POINTS]
Interactive_Point.0=0.5,20,-6,3,0,0,0,274,7,8,9,10,-3,4
interactive_point.1=0.5,-10,-6,3,0,0,0,-90
"""


class Fleet(unittest.TestCase):
    def test_datum_units_and_normal(self):
        a = native(CFG.encode("utf-8-sig"))
        self.assertEqual(a["door_rfu_m"], [-5 * 0.3048, 23 * 0.3048, 0.3048])
        self.assertAlmostEqual(a["sill_m"], 3.6576)
        self.assertAlmostEqual(a["nose_forward_m"], 7.3152)
        self.assertAlmostEqual(a["nose_right_m"], 0.1524)
        self.assertAlmostEqual(a["span_m"], 30.48)
        self.assertAlmostEqual(a["fuselage_m"], 37.4904)
        self.assertEqual(a["exit_yaw_deg"], -86)
        self.assertEqual(a["hood_inputs"], [7, 8, 9, 10, -3, 4])

    def test_uncertain_data(self):
        for old, new in (("reference_datum_position", "other"), ("-10,-6", "26,-6"),
                         ("-4,3", "25,3"), ("20,-6", "20,6"), ("274", "90"),
                         ("100", "nan"), ("100", "20\nwing_span=100")):
            with self.subTest(new=new), self.assertRaises(ValueError):
                native(CFG.replace(old, new).encode())

    def test_variants_and_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            roots = [("addon", root / "flyable"), ("ai", root / "traffic")]
            for sub in ("flyable/v1/attachments/body/config", "flyable/v2", "traffic/proxy"):
                (root / sub).mkdir(parents=True)
                (root / sub / "flight_model.cfg").write_text(CFG, encoding="ascii")
            first = scan(roots, gsx=True)
            self.assertEqual([a["source"] for a in first["aircraft"]], ["addon", "addon", "ai"])
            self.assertEqual(len({a["id"] for a in first["aircraft"]}), 3)
            with patch.object(Path, "read_bytes", side_effect=AssertionError("unexpected read")):
                self.assertEqual(scan(roots, gsx=True, reuse=first), first)
            (root / "flyable/v2/gsx.cfg").write_text(
                "[exit1]\npos=-1.5 7 0.4 90\n[aircraft]\nnosegear=7\n", encoding="ascii")
            (root / "traffic/proxy/flight_model.cfg").write_text("", encoding="ascii")
            second = scan(roots, gsx=True, reuse=first)
            self.assertEqual(second["unresolved"][0]["source"], "ai")
            a = second["aircraft"][1]
            self.assertEqual(a["sha256"], first["aircraft"][1]["sha256"])
            self.assertAlmostEqual(a["gsx_minus_native"]["door_rfu_m"][0], 0.024)
            self.assertAlmostEqual(a["gsx_minus_native"]["nose_forward_m"], -0.3152)
            self.assertNotIn("gsx_minus_native", scan(roots, reuse=second)["aircraft"][1])

    def test_cli_coverage(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "flight_model.cfg"
            cmd = [sys.executable, "-B", "-S", Path(__file__).with_name("jetway_fleet.py")]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
            for data, code in [("", 1), (CFG, 0)]:
                path.write_text(data, encoding="ascii")
                run = subprocess.run(cmd + ["--default", tmp], capture_output=True)
                self.assertEqual(run.returncode, code, run.stderr)
                self.assertEqual(len(json.loads(run.stdout)["unresolved"]), code)
                self.assertEqual(path.read_text(encoding="ascii"), data)

    def test_local_tree_only(self):
        with patch.object(Path, "lstat", side_effect=AssertionError("unexpected remote access")):
            with self.assertRaisesRegex(ValueError, "local"):
                scan([("ai", Path("//example.invalid/share/traffic"))])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "flight_model.cfg").write_bytes(CFG.encode())
            (root / "gsx.cfg").write_text("[exit1]", encoding="ascii")
            with patch.object(Path, "read_bytes", side_effect=AssertionError("unexpected read")):
                for target in (root, root / "flight_model.cfg", root / "gsx.cfg"):
                    def guard(path):
                        if path == target:
                            raise ValueError("Rejected link")
                    with patch("jetway_fleet.reject_link", side_effect=guard):
                        with self.assertRaisesRegex(ValueError, "Rejected link"):
                            scan([("addon", root)], gsx=True)

    def test_errors_do_not_copy_config_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            native_file = root / "flight_model.cfg"
            native_file.write_text(CFG.replace("wing_span=100", "wing_span=private"), encoding="ascii")
            result = scan([("addon", root)])
            self.assertIn("wing_span", result["unresolved"][0]["reason"])
            self.assertNotIn("private", result["unresolved"][0]["reason"])
            native_file.write_text(CFG, encoding="ascii")
            for data in ("private", "[exit1]\npos=private 1 2"):
                (root / "gsx.cfg").write_text(data, encoding="ascii")
                row, = scan([("addon", root)], gsx=True)["aircraft"]
                self.assertNotIn("private", row["gsx_issue"])


if __name__ == "__main__":
    unittest.main()
