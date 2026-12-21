"""End-to-end smoke tests for RapidPrototyper."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from rapidprototyper.core import dispatch_print, execute_workflow, get_status, watch_print


class TestSmoke(unittest.TestCase):
    """Verify core readiness, zero-hardware simulation, and hardware safety gate."""

    def test_sim_status_ok(self) -> None:
        res = get_status(mode="sim")
        self.assertEqual(res.status, "ok")
        self.assertEqual(res.mode, "sim")
        self.assertEqual(res.metrics["cloud_credits_used"], 0)
        self.assertIn("datacenter_taskboard", res.metrics["parts_catalog"])

    def test_sim_run_ok(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = execute_workflow(mode="sim", out_dir=tmp)
            self.assertEqual(res.status, "ok")
            self.assertEqual(res.metrics["v1_score"], "4/5")
            self.assertEqual(res.metrics["v2_score"], "5/5")
            self.assertTrue(Path(res.metrics["v2_stl"]).is_file())
            self.assertTrue(Path(res.metrics["gcode_3mf"]).is_file())

    def test_hardware_requires_confirm(self) -> None:
        res = execute_workflow(mode="hardware", confirm=False)
        self.assertEqual(res.status, "blocked")
        self.assertEqual(res.metrics["safety_gate"], "active")

    def test_hardware_dispatch_requires_confirm(self) -> None:
        res = dispatch_print("dummy.gcode.3mf", mode="hardware", confirm=False)
        self.assertEqual(res.status, "blocked")

    def test_sim_thermal_drift_auto_pause_writes_qa_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            execute_workflow(mode="sim", out_dir=tmp)
            res = watch_print(mode="sim", cycles=4, inject_fault="thermal-drift", out_dir=tmp)
            self.assertEqual(res.status, "paused_on_fault")
            self.assertEqual(res.metrics["gcode_state"], "PAUSE")
            qa_path = Path(res.metrics["qa_report"])
            self.assertTrue(qa_path.is_file())
            self.assertIn("thermal-drift", qa_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
