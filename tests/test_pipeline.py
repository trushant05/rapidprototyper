"""Comprehensive unit tests for CAD, DFM, slicer, voice, CLI, and PWA web studio."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

from rapidprototyper.cad_engine import export_all_formats, parse_stl, run_user_script
from rapidprototyper.cli import main as cli_main
from rapidprototyper.dfm import auto_repair_part, check_dfm
from rapidprototyper.drivers.bambu_lan import BambuLanConfig, evaluate_telemetry_fault
from rapidprototyper.parts import build_part, list_parts
from rapidprototyper.slicer import slice_stl
from rapidprototyper.voice import parse_part_intent
from rapidprototyper.webapp import INDEX_HTML, MANIFEST_JSON, StudioState


class TestCadAndDfm(unittest.TestCase):
    """Verify watertight CAD generation, custom scripts, 5-point DFM, and auto-repair."""

    def test_all_three_parts_watertight_and_dfm_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for part in list_parts():
                mesh, params = build_part(part, preset="nominal")
                arts = export_all_formats(mesh, out_dir=tmp, stem=part, params=params)
                parsed = parse_stl(arts["stl"])
                stats = parsed.stats()
                self.assertTrue(stats["is_watertight"], f"{part} must be watertight")
                self.assertEqual(stats["open_edges"], 0)
                self.assertEqual(stats["non_manifold_edges"], 0)
                self.assertGreater(stats["volume_cm3"], 0.0)
                self.assertTrue(Path(arts["step"]).read_text(encoding="utf-8").startswith("ISO-10303-21;"))
                self.assertIn("<svg", Path(arts["svg"]).read_text(encoding="utf-8"))

                report = check_dfm(arts["stl"], params=params)
                self.assertTrue(report.passed, f"{part} nominal failed DFM: {report.to_dict()}")
                self.assertEqual(report.score, "5/5")

    def test_taskboard_exact_envelope_180x120x28(self) -> None:
        mesh, _ = build_part("datacenter_taskboard", preset="nominal")
        box = mesh.bbox()
        self.assertEqual(box["size"], [180.0, 120.0, 28.0])

    def test_defect_detection_and_closed_loop_auto_repair_all_parts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for part in list_parts():
                res = auto_repair_part(part=part, preset="defect", out_dir=tmp)
                self.assertEqual(res["status"], "ok")
                self.assertTrue(res["repaired"])
                self.assertNotEqual(res["v1_score"], "5/5")
                self.assertEqual(res["v2_score"], "5/5")
                self.assertGreaterEqual(len(res["repairs_applied"]), 1)

    def test_overhang_detector_catches_steep_zed_tilt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mesh, params = build_part("zed_camera_mount", overrides={"tilt_deg": 56.0, "wall_mm": 3.0})
            arts = export_all_formats(mesh, out_dir=tmp, stem="zed_steep", params=params)
            rep = check_dfm(arts["stl"], params=params)
            self.assertFalse(rep.passed)
            overhang_chk = next(c for c in rep.checks if c.name == "overhang_ratio")
            self.assertFalse(overhang_chk.passed)

    def test_build_volume_exceeded_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mesh, params = build_part("datacenter_taskboard", overrides={"length_mm": 280.0})
            arts = export_all_formats(mesh, out_dir=tmp, stem="oversized", params=params)
            rep = check_dfm(arts["stl"], params=params)
            self.assertFalse(rep.passed)
            fit_chk = next(c for c in rep.checks if c.name == "build_volume_fit")
            self.assertFalse(fit_chk.passed)

    def test_custom_user_script_execution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "custom_enclosure.py"
            script.write_text(
                "def build(params):\n"
                "    s = GridSolid('custom_enclosure')\n"
                "    s.add_box(0, 60, 0, 40, 0, 20)\n"
                "    s.cut_box(3, 57, 3, 37, 3, 20)\n"
                "    return s\n",
                encoding="utf-8",
            )
            mesh, arts = run_user_script(script, out_dir=tmp)
            self.assertTrue(mesh.stats()["is_watertight"])
            self.assertTrue(Path(arts["stl"]).is_file())
            rep = check_dfm(arts["stl"])
            self.assertTrue(rep.passed)


class TestSlicerVoiceAndBambu(unittest.TestCase):
    """Verify local slicer container, voice intent parsing, and LAN fault logic."""

    def test_slicer_writes_valid_gcode_3mf_zip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mesh, params = build_part("datacenter_taskboard", preset="nominal")
            arts = export_all_formats(mesh, out_dir=tmp, stem="tb", params=params)
            manifest = slice_stl(arts["stl"], out_dir=tmp, material="PETG", layer_height_mm=0.20)
            self.assertEqual(manifest.layer_count, 140)
            self.assertGreater(manifest.filament_mass_g, 50.0)
            self.assertGreater(manifest.estimated_print_min, 30.0)
            out_3mf = Path(manifest.gcode_3mf_path)
            self.assertTrue(zipfile.is_zipfile(out_3mf))
            with zipfile.ZipFile(out_3mf, "r") as zf:
                names = zf.namelist()
                self.assertIn("Metadata/plate_1.gcode", names)
                self.assertIn("Metadata/slice_info.config", names)

    def test_voice_parser_mutates_parameters_and_guards_dispatch(self) -> None:
        intent = parse_part_intent("Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs")
        self.assertEqual(intent.action, "update_part")
        self.assertEqual(intent.part, "datacenter_taskboard")
        self.assertEqual(intent.updates["clearance_mm"], 0.35)
        self.assertEqual(intent.updates["clamp_tabs"], 4)
        self.assertEqual(intent.updates["mount_hole_mm"], 4.4)
        self.assertNotIn("material", intent.slice_options)

        intent_zed = parse_part_intent("Switch to ZED X Nano camera mount with 25 degree tilt")
        self.assertEqual(intent_zed.part, "zed_camera_mount")
        self.assertEqual(intent_zed.updates["tilt_deg"], 25.0)

        intent_print = parse_part_intent("Send to Bambu P2S now")
        self.assertEqual(intent_print.action, "dispatch_request")
        self.assertTrue(intent_print.requires_confirm)

    def test_bambu_fault_evaluator_detects_thermal_and_extrusion_faults(self) -> None:
        cfg = BambuLanConfig(host="192.168.1.120", serial="01P00A412345678", access_code="12345678")
        self.assertTrue(cfg.is_configured)
        self.assertEqual(cfg.report_topic, "device/01P00A412345678/report")
        self.assertEqual(cfg.request_topic, "device/01P00A412345678/request")

        f_therm = evaluate_telemetry_fault(
            {"gcode_state": "RUNNING", "nozzle_temp_c": 238.0, "nozzle_target_c": 220.0, "flow_rate_pct": 100.0}
        )
        self.assertIsNotNone(f_therm)
        self.assertEqual(f_therm["fault_type"], "thermal-drift")  # type: ignore[index]

        f_stall = evaluate_telemetry_fault(
            {"gcode_state": "RUNNING", "nozzle_temp_c": 220.0, "nozzle_target_c": 220.0, "flow_rate_pct": 18.0}
        )
        self.assertIsNotNone(f_stall)
        self.assertEqual(f_stall["fault_type"], "extrusion-stall")  # type: ignore[index]


class TestWebStudioAndCli(unittest.TestCase):
    """Verify air-gapped PWA studio state and compact CLI JSON payloads."""

    def test_pwa_zero_external_cdns_and_state_lifecycle(self) -> None:
        self.assertNotIn("https://", INDEX_HTML)
        self.assertNotIn("http://", INDEX_HTML)
        self.assertEqual(MANIFEST_JSON["display"], "standalone")

        with tempfile.TemporaryDirectory() as tmp:
            studio = StudioState(out_dir=tmp, mode="sim")
            self.assertTrue(studio.dfm["passed"])
            studio.rebuild(preset="defect")
            self.assertFalse(studio.dfm["passed"])
            studio.run_repair()
            self.assertTrue(studio.dfm["passed"])
            blocked = studio.handle_dispatch(confirm=False)
            self.assertEqual(blocked["status"], "blocked")
            ok = studio.handle_dispatch(confirm=True)
            self.assertEqual(ok["status"], "ok")
            watch = studio.handle_watch(inject_fault="extrusion-stall")
            self.assertEqual(watch["status"], "paused_on_fault")
            self.assertIn("extrusion-stall", studio.qa_report_md)

    def test_cli_json_compactness_under_450_tokens(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for argv in (
                ["status", "--mode", "sim"],
                ["generate", "--part", "datacenter_taskboard", "--out-dir", tmp],
                ["auto-repair", "--part", "datacenter_taskboard", "--preset", "defect", "--out-dir", tmp],
                ["converse", "Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs", "--out-dir", tmp],
            ):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    rc = cli_main(argv)
                self.assertEqual(rc, 0, argv)
                raw = buf.getvalue()
                parsed = json.loads(raw)
                self.assertEqual(parsed["project"], "rapidprototyper")
                self.assertLess(len(raw) // 4, 450, f"CLI output too large for {argv}: {len(raw)} chars")


if __name__ == "__main__":
    unittest.main()
