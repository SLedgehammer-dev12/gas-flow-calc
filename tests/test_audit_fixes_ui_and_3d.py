import csv
import tkinter as tk
from unittest.mock import MagicMock, patch
import pytest

from controllers import GasFlowController
from reporting import format_min_diameter_report, format_pressure_drop_report
from services.report_service import ReportService
from target_utils import TARGET_PRESSURE_DROP, TARGET_MAX_LENGTH, TARGET_MIN_DIAMETER
from tests.conftest import requires_tk
from ui.schematic import SchematicDrawer
from ui.view_3d import build_3d_pipeline_figure, show_3d_pipeline


class TestAuditFixesReportingAndServices:
    def test_format_min_diameter_report_handles_error_dict(self):
        """Finding #6: Error dict from calculate_min_diameter must not raise KeyError."""
        inputs = {"P_in": 50e5, "T": 298.15, "mole_fractions": {"Methane": 1.0}}
        result = {"error": "Uygun standart boru bulunamadi.", "profile_data": {"distance": [0.0], "pressure": [50e5], "velocity": [0.0]}}
        text = format_min_diameter_report(inputs, result)
        assert "Uygun standart boru bulunamadi." in text

    def test_format_pressure_drop_report_includes_advanced_mode_and_safe_sort(self):
        """Finding #17: Reports include choked/erosion/empirical and handle None mole fractions."""
        inputs = {"P_in": 50e5, "T": 298.15, "mole_fractions": {"Methane": 0.9, "Ethane": None}}
        result = {
            "P_out": 48e5, "delta_p_total": 2e5, "delta_p_pipe": 1.8e5, "delta_p_fittings": 0.2e5,
            "velocity_in": 10.0, "velocity_out": 10.4, "Re": 500000, "f": 0.015,
            "choked_status": "Warning (Mach > 0.8)",
            "erosion_velocity": 22.5,
            "empirical": {
                "weymouth": {"delta_p": 1.9e5, "P_out": 48.1e5},
                "panhandle_a": {"delta_p": 1.7e5, "P_out": 48.3e5},
            },
        }
        text = format_pressure_drop_report(inputs, result)
        assert "Warning (Mach > 0.8)" in text
        assert "22.50" in text
        assert "1.9000" in text

    def test_report_service_rejects_empty_distance_and_writes_translated_csv(self, tmp_path):
        """Finding #17: Empty distance list must not open save dialog; valid profile writes CSV."""
        app = MagicMock()
        app.last_result = {"profile_data": {"distance": [], "pressure": [], "velocity": []}}
        svc = ReportService(app)
        with patch("services.report_service.messagebox") as mock_mb, \
             patch("services.report_service.filedialog") as mock_fd:
            svc.export_profile_to_csv()
            mock_fd.asksaveasfilename.assert_not_called()
            mock_mb.showinfo.assert_called_once()

        csv_file = tmp_path / "profile.csv"
        app.last_result = {"profile_data": {"distance": [0.0, 100.0], "pressure": [50e5, 49e5], "velocity": [10.0, 10.2]}}
        with patch("services.report_service.messagebox"), \
             patch("services.report_service.filedialog.asksaveasfilename", return_value=str(csv_file)):
            svc.export_profile_to_csv()
        with open(csv_file, "r", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
        assert len(rows) == 3
        assert rows[1] == ["0.0", "5000000.0", "10.0"]


class TestAuditFixesControllers:
    def test_controller_parses_turkish_comma_decimals_and_allows_zero_barg(self):
        """Findings #7 & #18: Comma decimals parse cleanly and 0 Barg (= 1.01325 Bara) is valid."""
        ctrl = GasFlowController()
        ui_state = {
            "gas_components": {"Methane": "98,5", "Ethane": "1,5"},
            "comp_type": "mol",
            "p_in": "0,0", "p_unit": "Barg",
            "t_val": "20,5", "t_unit": "°C",
            "flow_val": "100,5", "flow_unit": "Sm3/h",
            "calc_target": TARGET_PRESSURE_DROP,
            "thermo_model": "CoolProp (High Accuracy EOS)",
            "flow_type": "compressible",
            "len_val": "50,5", "diam_val": "114,3", "thick_val": "6,02",
        }
        inputs, errors = ctrl.prepare_inputs(ui_state)
        assert errors is None
        assert inputs["P_in"] == pytest.approx(1.01325e5, rel=1e-4)
        assert inputs["T"] == pytest.approx(293.65, rel=1e-4)
        assert inputs["flow_rate"] == pytest.approx(100.5)

    def test_controller_rejects_target_pressure_above_inlet_and_nonpositive_factors(self):
        """Finding #18: Validate P_out_target < P_in and F/E/T > 0."""
        ctrl = GasFlowController()
        base = {
            "gas_components": {"Methane": "100"}, "comp_type": "mol",
            "p_in": 10.0, "p_unit": "Bara", "t_val": 20.0, "t_unit": "°C",
            "flow_val": 1000.0, "flow_unit": "Sm3/h",
            "thermo_model": "CoolProp (High Accuracy EOS)", "flow_type": "compressible",
            "diam_val": 114.3, "thick_val": 6.02, "len_val": 100.0,
        }
        _, errs_ml = ctrl.prepare_inputs({
            **base, "calc_target": TARGET_MAX_LENGTH, "target_p_val": 12.0, "target_p_unit": "Bara",
        })
        assert errs_ml is not None and len(errs_ml) >= 1

        _, errs_md = ctrl.prepare_inputs({
            **base, "calc_target": TARGET_MIN_DIAMETER, "max_vel_val": 20.0,
            "p_design_val": 50.0, "p_design_unit": "Barg", "smys_val": 241.0,
            "factor_f": 0.0, "factor_e": 1.0, "factor_t": 1.0,
        })
        assert errs_md is not None and len(errs_md) >= 1


class TestAuditFixesSchematicAnd3D:
    def _mock_app(self, target=TARGET_PRESSURE_DROP, theme="light", p_unit="Psig", p_in=1000.0):
        app = MagicMock()
        app.font_family = "Arial"
        app.current_theme = theme
        app.schematic_state = "completed"
        app.last_calculation_time = "12:00:00"
        app.calc_target.get.return_value = target
        app.p_in_var.get.return_value = p_in
        app.p_unit.get.return_value = p_unit
        app.t_var.get.return_value = 25.0
        app.t_unit.get.return_value = "°C"
        app.flow_var.get.return_value = 10000.0
        app.flow_unit.get.return_value = "Sm³/h"
        app.diam_var.get.return_value = 219.1
        app.thick_var.get.return_value = 8.18
        app.len_var.get.return_value = 1000.0
        app.target_p_var.get.return_value = 40.0
        app.target_p_unit.get.return_value = "Barg"
        app.fitting_counts = {}
        app.schematic_canvas.winfo_width.return_value = 450
        app.schematic_canvas.winfo_height.return_value = 320
        return app

    def test_schematic_psig_dp_percentage_uses_si_pressure(self):
        """Finding #10: ΔP % under Psig must convert inlet pressure to bar, not divide bar by psi."""
        app = self._mock_app(target=TARGET_PRESSURE_DROP, p_unit="Psig", p_in=1000.0)
        # 1000 Psig ~ 69.96 bara; delta_p = 10 bar => ~14.3% (old bug showed 1.0%)
        app.last_result = {
            "P_out": 59.96e5, "delta_p_total": 10e5, "delta_p_pipe": 9e5, "delta_p_fittings": 1e5,
            "velocity_in": 10.0, "velocity_out": 11.5, "Re": 5e5, "f": 0.015,
            "gas_props_in": {"density": 50.0},
        }
        drawer = SchematicDrawer(app)
        drawer.draw_schematic()
        texts = [
            call.kwargs.get("text", "")
            for call in app.schematic_canvas.create_text.call_args_list
        ]
        dp_texts = [txt for txt in texts if "ΔP =" in txt]
        assert dp_texts and "14.3%" in dp_texts[0], f"Unexpected ΔP text: {dp_texts}"

    def test_schematic_min_diameter_uses_outlet_velocity_and_contrast_hex(self):
        """Finding #10: Min-diameter badge must use velocity_out, and contrast theme _lighten works."""
        assert SchematicDrawer._lighten("#333") != "#333"
        assert SchematicDrawer._darken("#333") != "#333"

        app = self._mock_app(target=TARGET_MIN_DIAMETER, theme="contrast")
        app.last_result = {
            "selected_pipe": {"nominal": "6", "schedule": "40", "OD_mm": 168.3, "D_inner_mm": 154.08, "t_mm": 7.11, "t_required_mm": 3.5, "weight_per_m": 28.26},
            "velocity_in": 8.0, "velocity_out": 19.2, "max_vel": 20.0,
            "Re": 4e5, "f": 0.014, "gas_props_in": {"density": 35.0},
        }
        drawer = SchematicDrawer(app)
        drawer.draw_schematic()
        texts = [
            call.kwargs.get("text", "")
            for call in app.schematic_canvas.create_text.call_args_list
        ]
        assert any("19.2 m/s" in txt for txt in texts), f"Expected velocity_out 19.2 m/s in {texts}"

    def test_schematic_all_targets_and_themes_render_without_error(self):
        """Finding #10: Smoke test all targets and themes including invalid/TclError inputs."""
        for target in (TARGET_PRESSURE_DROP, TARGET_MAX_LENGTH, TARGET_MIN_DIAMETER):
            for theme in ("light", "dark", "contrast"):
                app = self._mock_app(target=target, theme=theme)
                app.diam_var.get.side_effect = tk.TclError("bad float")
                app.last_result = None
                app.schematic_state = "pending"
                SchematicDrawer(app).draw_schematic()

    def test_3d_pipeline_figure_builds_for_pressure_and_velocity_all_themes(self):
        """New 3D View: build_3d_pipeline_figure renders 3D cylinder mesh across metrics and themes."""
        sample_result = {
            "selected_pipe": {"nominal": "8", "schedule": "40", "OD_mm": 219.1},
            "profile_data": {
                "distance": [0.0, 250.0, 500.0, 750.0, 1000.0],
                "pressure": [50e5, 49.2e5, 48.3e5, 47.4e5, 46.5e5],
                "velocity": [10.0, 10.2, 10.4, 10.6, 10.9],
            },
        }
        for metric in ("pressure", "velocity"):
            for theme in ("light", "dark", "contrast"):
                fig, ax = build_3d_pipeline_figure(sample_result, metric=metric, theme=theme)
                assert fig is not None and ax is not None
                assert ax.name == "3d"
                fig.clear()

    @requires_tk
    def test_3d_pipeline_widget_renders_in_tk_container(self):
        """New 3D View: show_3d_pipeline embeds 3D canvas + controls in Tk container and cleans up."""
        try:
            root = tk.Tk()
            root.withdraw()
        except tk.TclError:
            pytest.skip("Tk not available")
        try:
            frame = tk.Frame(root)
            show_3d_pipeline(frame, None)
            assert len(frame.winfo_children()) == 1  # empty hint label

            sample_result = {
                "profile_data": {
                    "distance": [0.0, 50.0, 100.0],
                    "pressure": [50e5, 49e5, 48e5],
                    "velocity": [10.0, 10.2, 10.5],
                }
            }
            show_3d_pipeline(frame, sample_result)
            assert getattr(frame, "_active_3d_fig", None) is not None
            assert len(frame.winfo_children()) >= 2
            # Re-render cleans up previous figure cleanly
            show_3d_pipeline(frame, sample_result, metric="velocity")
            assert getattr(frame, "_active_3d_fig", None) is not None
        finally:
            root.destroy()
