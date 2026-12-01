import csv
import os
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch

import pytest

from target_utils import TARGET_MAX_LENGTH, TARGET_MIN_DIAMETER, TARGET_PRESSURE_DROP
from tests.conftest import requires_tk
from translations import t


def _run_ui_calc_and_wait(app, root, timeout=20.0):
    """Trigger start_calculation() and wait for worker thread, then drive UI completion."""
    app.start_calculation()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not app.calc_queue.empty():
            app.check_calc_queue()
            app.reset_progress_button()
            root.update_idletasks()
            return
        time.sleep(0.02)
    raise AssertionError(
        f"Calculation did not finish within {timeout}s (state={app.schematic_state}, calculating={app.is_calculating})"
    )


@requires_tk
@pytest.mark.ui
class TestEndToEndWorkflows(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env_patcher = patch.dict(
            os.environ,
            {"LOCALAPPDATA": self.temp_dir.name, "APPDATA": self.temp_dir.name},
            clear=False,
        )
        self.env_patcher.start()

        try:
            self.root = tk.Tk()
            self.root.withdraw()
        except tk.TclError:
            self.env_patcher.stop()
            self.temp_dir.cleanup()
            raise unittest.SkipTest("Tk not available")

        import main
        self.p_silent = patch.object(main.GasFlowCalculatorApp, "silent_update_check", lambda self: None)
        self.p_changelog = patch.object(main.GasFlowCalculatorApp, "check_changelog", lambda self: None)
        self.p_showerror = patch("main.messagebox.showerror")
        self.p_silent.start()
        self.p_changelog.start()
        self.mock_showerror = self.p_showerror.start()

        self.app = main.GasFlowCalculatorApp(self.root)
        self.root.update_idletasks()

    def tearDown(self):
        for after_id in self.root.tk.call("after", "info"):
            try:
                self.root.after_cancel(after_id)
            except (tk.TclError, RuntimeError):
                pass
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        self.p_showerror.stop()
        self.p_changelog.stop()
        self.p_silent.stop()
        self.env_patcher.stop()
        self.temp_dir.cleanup()

    def test_e2e_pressure_drop_sm3h_and_kgs_parity(self):
        self.app.calc_target.set(TARGET_PRESSURE_DROP)
        self.app.p_in_var.set(50.0)
        self.app.p_unit.set("Barg")
        self.app.t_var.set(20.0)
        self.app.t_unit.set("°C")
        self.app.flow_var.set(50000.0)
        self.app.flow_unit.set("Sm³/h")
        self.app.flow_type.set(t("flow_compressible"))
        self.app.thermo_model.set("CoolProp (High Accuracy EOS)")
        self.app.diam_var.set(219.1)
        self.app.thick_var.set(8.18)
        self.app.len_var.set(2000.0)
        self.app.update_ui_visibility()

        _run_ui_calc_and_wait(self.app, self.root)
        self.assertEqual(self.app.schematic_state, "completed")
        res_sm3 = dict(self.app.last_result)
        self.assertLess(res_sm3["P_out"], 51.01325e5)
        self.assertGreater(res_sm3["delta_p_total"], 0)
        self.assertGreater(len(self.app.res_tree.get_children()), 3)
        self.assertGreater(len(self.app.prof_tree.get_children()), 0)
        self.assertGreater(len(self.app.charts_container.winfo_children()), 0)
        self.assertIn("Basinc", self.app.results_panel.get_report().replace("ı", "i"))

        # Equivalent kg/s run via UI
        self.app.flow_var.set(res_sm3["m_dot"])
        self.app.flow_unit.set("kg/s")
        _run_ui_calc_and_wait(self.app, self.root)
        self.assertEqual(self.app.schematic_state, "completed")
        res_kgs = self.app.last_result

        self.assertAlmostEqual(
            res_sm3["P_out"],
            res_kgs["P_out"],
            delta=res_sm3["P_out"] * 0.005,
        )
        self.assertAlmostEqual(
            res_sm3["delta_p_total"],
            res_kgs["delta_p_total"],
            delta=max(100.0, res_sm3["delta_p_total"] * 0.005),
        )

    def test_e2e_max_length_advanced_mode_with_ball_valve_kv(self):
        self.app.calc_target.set(TARGET_MAX_LENGTH)
        self.app.p_in_var.set(50.0)
        self.app.p_unit.set("Barg")
        self.app.target_p_var.set(40.0)
        self.app.target_p_unit.set("Barg")
        self.app.t_var.set(20.0)
        self.app.t_unit.set("°C")
        self.app.flow_var.set(50000.0)
        self.app.flow_unit.set("Sm³/h")
        self.app.flow_type.set(t("flow_compressible"))
        self.app.diam_var.set(219.1)
        self.app.thick_var.set(8.18)
        self.app.len_var.set(50000.0)  # leftover length must not break L=0 check
        self.app.advanced_mode.set(True)
        self.app.fitting_counts["Küresel Vana (Tam Açık)"].set(2)
        self.app.ball_valve_kv.set(4000.0)
        self.app.update_ui_visibility()

        _run_ui_calc_and_wait(self.app, self.root)
        self.assertEqual(self.app.schematic_state, "completed")
        res = self.app.last_result
        self.assertNotIn("error", res)
        self.assertGreater(res["L_max"], 0)
        self.assertIn("erosion_velocity", res)
        self.assertIn("empirical", res)

        tree_labels = [self.app.res_tree.item(iid, "values")[0] for iid in self.app.res_tree.get_children()]
        self.assertTrue(any("Weymouth" in lbl for lbl in tree_labels))

    def test_e2e_min_diameter_compressible_syncs_pipe_fields(self):
        self.app.calc_target.set(TARGET_MIN_DIAMETER)
        self.app.p_in_var.set(50.0)
        self.app.p_unit.set("Barg")
        self.app.t_var.set(20.0)
        self.app.t_unit.set("°C")
        self.app.flow_var.set(50000.0)
        self.app.flow_unit.set("Sm³/h")
        self.app.flow_type.set(t("flow_compressible"))
        self.app.max_vel_var.set(20.0)
        self.app.p_design_var.set(60.0)
        self.app.p_design_unit.set("Barg")
        self.app.smys_var.set(241.0)
        self.app.len_var.set(1000.0)
        self.app.update_ui_visibility()

        _run_ui_calc_and_wait(self.app, self.root)
        self.assertEqual(self.app.schematic_state, "completed")
        sel = self.app.last_result["selected_pipe"]
        self.assertIsNotNone(sel)
        self.assertEqual(self.app.nps_combo.get(), sel["nominal"])
        self.assertEqual(self.app.schedule_combo.get(), sel["schedule"])
        self.assertEqual(self.app.diam_var.get(), sel["OD_mm"])
        self.assertEqual(self.app.thick_var.get(), sel["t_mm"])
        self.assertEqual(str(self.app.ent_diam.cget("state")), "disabled")

    def test_e2e_project_save_load_and_report_csv_export(self):
        project_path = os.path.join(self.temp_dir.name, "project.json")
        report_path = os.path.join(self.temp_dir.name, "report.txt")
        csv_path = os.path.join(self.temp_dir.name, "profile.csv")

        self.app.calc_target.set(TARGET_PRESSURE_DROP)
        self.app.p_in_var.set(42.0)
        self.app.opt_weight_var.set(True)
        self.app.fast_calc_var.set(False)
        self.app.ball_valve_kv.set(300.0)
        self.app.advanced_mode.set(True)
        self.app.diam_var.set(219.1)
        self.app.thick_var.set(8.18)
        self.app.len_var.set(1000.0)
        self.app.flow_var.set(30000.0)

        with patch("state_manager.filedialog.asksaveasfilename", return_value=project_path), \
             patch("state_manager.messagebox.showinfo"):
            self.app.save_project()
        self.assertTrue(os.path.exists(project_path))

        # Mutate state then load back
        self.app.p_in_var.set(11.0)
        self.app.opt_weight_var.set(False)
        self.app.fast_calc_var.set(True)
        self.app.ball_valve_kv.set(0.0)
        self.app.advanced_mode.set(False)

        with patch("state_manager.filedialog.askopenfilename", return_value=project_path), \
             patch("state_manager.messagebox.showinfo"):
            self.app.load_project()

        self.assertEqual(self.app.p_in_var.get(), 42.0)
        self.assertEqual(self.app.opt_weight_var.get(), True)
        self.assertEqual(self.app.fast_calc_var.get(), False)
        self.assertEqual(self.app.ball_valve_kv.get(), 300.0)
        self.assertEqual(self.app.advanced_mode.get(), True)

        gas_labels = [
            child.cget("text")
            for row in self.app.gas_list_inner.winfo_children()
            for child in row.winfo_children()
            if child.winfo_class() == "TLabel"
        ]
        self.assertTrue(gas_labels)
        self.assertFalse(any(lbl.startswith("{") for lbl in gas_labels))

        # Run calculation and export report + CSV
        self.app.update_ui_visibility()
        _run_ui_calc_and_wait(self.app, self.root)
        self.assertEqual(self.app.schematic_state, "completed")

        with patch("services.report_service.filedialog.asksaveasfilename", return_value=report_path), \
             patch("services.report_service.messagebox.showinfo"):
            self.app.save_report()
        self.assertTrue(os.path.exists(report_path))
        self.assertGreater(os.path.getsize(report_path), 50)

        with patch("services.report_service.filedialog.asksaveasfilename", return_value=csv_path), \
             patch("services.report_service.messagebox.showinfo"):
            self.app.export_profile_to_csv()
        self.assertTrue(os.path.exists(csv_path))
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
        self.assertGreater(len(rows), 2)

    def test_e2e_psig_kelvin_srk_and_gerg88_models(self):
        self.app.calc_target.set(TARGET_PRESSURE_DROP)
        self.app.p_in_var.set(725.0)
        self.app.p_unit.set("Psig")
        self.app.t_var.set(300.0)
        self.app.t_unit.set("K")
        self.app.flow_var.set(50000.0)
        self.app.flow_unit.set("Sm³/h")
        self.app.flow_type.set(t("flow_compressible"))
        self.app.diam_var.set(219.1)
        self.app.thick_var.set(8.18)
        self.app.len_var.set(1000.0)
        self.app.update_ui_visibility()

        for model in ("Soave-Redlich-Kwong (SRK EOS)", "GERG-88 (Virial EOS)"):
            self.app.thermo_model.set(model)
            _run_ui_calc_and_wait(self.app, self.root)
            self.assertEqual(self.app.schematic_state, "completed", f"Failed for {model}")
            res = self.app.last_result
            self.assertLess(res["P_out"], 52e5)
            self.assertGreater(res["gas_props_in"]["density"], 20.0)

    def test_e2e_theme_switch_and_schematic_charts_redraw(self):
        self.app.calc_target.set(TARGET_PRESSURE_DROP)
        self.app.p_in_var.set(40.0)
        self.app.diam_var.set(219.1)
        self.app.thick_var.set(8.18)
        self.app.len_var.set(1000.0)
        self.app.flow_var.set(30000.0)
        self.app.update_ui_visibility()

        for theme_name in ("light", "dark", "contrast"):
            self.app.change_theme(theme_name)
            self.assertEqual(self.app.current_theme, theme_name)
            _run_ui_calc_and_wait(self.app, self.root)
            self.assertEqual(self.app.schematic_state, "completed")
            self.assertGreater(len(self.app.charts_container.winfo_children()), 0)
            self.app.results_panel.select_tab("schematic")
            with patch.object(self.app.schematic_canvas, "winfo_width", return_value=700), \
                 patch.object(self.app.schematic_canvas, "winfo_height", return_value=500):
                self.app.refresh_schematic()
            self.assertGreater(len(self.app.schematic_canvas.find_all()), 0)
