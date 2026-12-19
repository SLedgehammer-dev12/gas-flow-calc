import csv
import json
import os
import tempfile
import tkinter as tk
from unittest.mock import MagicMock, patch

import pytest

import auth
import updater
from controllers import GasFlowController
from reporting import (
    format_max_length_report,
    format_min_diameter_report,
    format_pressure_drop_report,
)
from services.progress import ProgressService
from services.report_service import ReportService, _csv_safe_cell
from services.update_service import UpdateService
from state_manager import StateManager
from target_utils import TARGET_MAX_LENGTH, TARGET_MIN_DIAMETER, TARGET_PRESSURE_DROP
from tests.conftest import requires_tk
from translations import get_language, set_language, t
from ui.view_3d import build_3d_pipeline_figure
from ui.widgets import ValidatedEntry, ValidationHelper


class TestVisualizationAndWidgetsFixes:
    def test_3d_figure_handles_malformed_od_zero_span_and_transition(self):
        result = {
            "P_out": 40e5,
            "velocity_in": 12.0,
            "velocity_out": 14.0,
            "transition_to_two_phase_m": 0.0,
            "selected_pipe": {"OD_mm": "not-a-number"},
            "profile_data": {
                "distance": [0.0, 0.0],
                "pressure": [45e5, 45e5],
                "velocity": [-1.0, 14.0],
            },
        }
        fig, ax = build_3d_pipeline_figure(result, metric="velocity", theme="light")
        assert fig is not None and ax is not None
        fig.clf()

    def test_validation_helper_rejects_nan_inf_overflow_and_float_ints(self):
        assert ValidationHelper.parse_float("nan") is None
        assert ValidationHelper.parse_float("inf") is None
        assert ValidationHelper.parse_float("-inf") is None
        assert ValidationHelper.parse_float("1e400") is None
        assert ValidationHelper.parse_int("3.5") is None
        assert ValidationHelper.parse_int("3.0") == 3

    @requires_tk
    def test_validated_entry_rejects_nan_inf_and_decimal_int(self):
        root = tk.Tk()
        root.withdraw()
        try:
            v_f = tk.StringVar(master=root, value="nan")
            ent_f = ValidatedEntry(root, textvariable=v_f, validation_type="float", min_value=0.0)
            assert ent_f.validate_now() is False
            v_f.set("inf")
            assert ent_f.validate_now() is False
            v_f.set("12,5")
            assert ent_f.validate_now() is True

            v_i = tk.StringVar(master=root, value="2.5")
            ent_i = ValidatedEntry(root, textvariable=v_i, validation_type="int", min_value=0)
            assert ent_i.validate_now() is False
            v_i.set("2")
            assert ent_i.validate_now() is True
        finally:
            root.destroy()


class TestControllerAndReportingFixes:
    def _base_state(self, **overrides):
        base = {
            "gas_components": {"METHANE": "100"},
            "comp_type": "mol",
            "p_in": 20.0,
            "p_unit": "Barg",
            "t_val": 25.0,
            "t_unit": "°C",
            "flow_val": 5000.0,
            "flow_unit": "Sm³/h",
            "calc_target": TARGET_PRESSURE_DROP,
            "thermo_model": "CoolProp (High Accuracy EOS)",
            "flow_type": "compressible",
            "len_val": 100.0,
            "diam_val": 114.3,
            "thick_val": 6.02,
            "target_p_val": 15.0,
            "target_p_unit": "Barg",
            "max_vel_val": 20.0,
            "p_design_val": 50.0,
            "p_design_unit": "Barg",
            "smys_val": 241.0,
            "factor_f": 0.72,
            "factor_e": 1.0,
            "factor_t": 1.0,
            "fitting_counts": {},
        }
        base.update(overrides)
        return base

    def test_controller_rejects_blank_required_inputs_and_zero_thickness(self):
        ctrl = GasFlowController()
        for overrides in (
            {"t_val": ""},
            {"len_val": ""},
            {"p_in": ""},
            {"thick_val": 0.0},
            {"calc_target": TARGET_MAX_LENGTH, "thick_val": 0.0},
            {"calc_target": TARGET_MIN_DIAMETER, "max_vel_val": ""},
            {"calc_target": TARGET_MIN_DIAMETER, "factor_f": ""},
        ):
            inputs, errors = ctrl.prepare_inputs(self._base_state(**overrides))
            assert inputs is None
            assert errors and len(errors) >= 1

    def test_controller_and_reporting_localize_formula_and_handle_none_temp(self):
        prev_lang = get_language()
        try:
            set_language("en")
            ctrl = GasFlowController()
            result = {
                "P_out": 15e5,
                "delta_p_total": 5e5,
                "delta_p_pipe": 4e5,
                "delta_p_fittings": 1e5,
                "velocity_in": 10.0,
                "velocity_out": 12.0,
                "Re": 120000,
                "f": 0.018,
                "length_clamped": True,
                "choked_code": "mach_warn",
                "phase_info": {
                    "phase": "two_phase",
                    "warning_level": "warning",
                    "warning_code": "two_phase",
                    "formula_mode": "two_phase",
                },
                "gas_props_in": {"density": 10.0},
            }
            rows = ctrl.get_results_table_data(result, TARGET_PRESSURE_DROP, self._base_state())
            joined = " ".join(str(r) for r in rows)
            assert "Lockhart-Martinelli (Two-Phase Correlation)" in joined
            assert "1,000,000 m" in joined

            report = format_pressure_drop_report({"P_in": 20e5, "T": None}, result)
            assert "-273.15" not in report
            assert "Lockhart-Martinelli (Two-Phase Correlation)" in report
            assert "Warning (Mach > 0.8)" in report
            assert "Two-phase flow" in report

            ml_report = format_max_length_report({"P_in": 20e5}, {"L_max": 500.0, "length_clamped": True})
            assert "1,000,000 m" in ml_report

            md_report = format_min_diameter_report({"P_in": 20e5}, {"error": "none found"})
            assert "none found" in md_report
        finally:
            set_language(prev_lang)

    def test_report_service_checks_empty_before_dialog_and_sanitizes_csv(self, tmp_path):
        app = MagicMock()
        app.results_panel.get_report.return_value = "   "
        svc = ReportService(app)
        with patch("services.report_service.filedialog") as mock_fd, \
             patch("services.report_service.messagebox") as mock_mb:
            svc.save_report()
            mock_fd.asksaveasfilename.assert_not_called()
            mock_mb.showwarning.assert_called_once()

        assert _csv_safe_cell("=CMD()") == "'=CMD()"
        assert _csv_safe_cell("+1+1") == "'+1+1"
        assert _csv_safe_cell("-5") == "'-5"
        assert _csv_safe_cell("@SUM") == "'@SUM"
        assert _csv_safe_cell(12.5) == 12.5

        csv_file = tmp_path / "safe.csv"
        app.last_result = {
            "profile_data": {
                "distance": ["=1+1", 10.0],
                "pressure": [50e5],
                "velocity": ["+A", 12.0],
            }
        }
        with patch("services.report_service.filedialog.asksaveasfilename", return_value=str(csv_file)), \
             patch("services.report_service.messagebox"):
            svc.export_profile_to_csv()
        app.log_message.assert_called()
        with open(csv_file, "r", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
        assert rows[1][0] == "'=1+1"
        assert rows[1][2] == "'+A"


class TestStateAndProgressFixes:
    @requires_tk
    def test_state_manager_rejects_nan_json_and_normalizes_custom_nps(self, tmp_path):
        from tests.test_state_manager import MockApp

        app = MockApp()
        try:
            sm = StateManager(app)
            app.nps_combo.set(t("pipe_custom_nps"))
            st = sm.get_ui_state()
            assert st["nps_val"] == "__custom__"

            app.p_in_var._tk.globalsetvar(app.p_in_var._name, "")
            raw_st = sm.get_ui_state(raw_for_validation=True)
            assert raw_st["p_in"] is None
            safe_st = sm.get_ui_state(raw_for_validation=False)
            assert safe_st["p_in"] == 0.0

            bad_session = tmp_path / "bad_session.json"
            bad_session.write_text('{"p_in": NaN}', encoding="utf-8")
            with patch.object(sm, "_get_session_file_path", return_value=str(bad_session)):
                sm._restore_session_after_lang_change()
            assert not bad_session.exists()
            assert any("WARNING" == lvl for lvl, _ in app._log_messages)
        finally:
            app.destroy()

    def test_progress_service_cancels_animation_and_formats_percent(self):
        app = MagicMock()
        app.root.after.return_value = "after-id-1"
        svc = ProgressService(app)
        svc.is_calculating = True
        svc.progress_value = 50
        svc.start_animation()
        assert svc._anim_after_id == "after-id-1"
        svc.reset()
        app.root.after_cancel.assert_called_once_with("after-id-1")
        assert svc._anim_after_id is None
        assert "42" in svc._format_progress_text(42)


class TestSecurityAndUpdaterFixes:
    def test_auth_turkish_uppercase_lockout_cycle_reset_and_empty_no_sleep(self):
        ok, _ = auth.validate_password_strength("şifre123İ")
        assert ok is True

        with tempfile.TemporaryDirectory() as td:
            with patch.dict(os.environ, {"LOCALAPPDATA": td, "APPDATA": td}, clear=False):
                auth._lockout_state["login"] = {
                    "attempts": 2,
                    "locked_until": 0.0,
                    "lockout_cycles": 3,
                    "total_attempts": 10,
                }
                auth._reset_lockout("login")
                assert auth._lockout_state["login"]["lockout_cycles"] == 0

        fake_dlg = MagicMock()
        fake_dlg.username_var.get.return_value = ""
        fake_dlg.password_var.get.return_value = ""
        with patch("auth.time.sleep") as mock_sleep, patch("auth.messagebox.showerror"):
            auth.LoginDialog._do_login(fake_dlg)
            mock_sleep.assert_not_called()

    def test_updater_frozen_zip_block_checksums_redirect_auth_and_keyfile(self, tmp_path):
        with patch.dict(os.environ, {"LOCALAPPDATA": str(tmp_path), "APPDATA": str(tmp_path)}, clear=False):
            cfg_file = os.path.join(str(tmp_path), "Gas Flow Calc", "config.json")
            os.makedirs(os.path.dirname(cfg_file), exist_ok=True)
            with open(cfg_file, "w", encoding="utf-8") as f:
                json.dump({"github_token": "ghp_plainToken12345"}, f)

            inst = updater.Updater()
            assert inst.github_token == "ghp_plainToken12345"
            with open(cfg_file, "r", encoding="utf-8") as f:
                saved = json.load(f)
            assert saved["github_token"] != "ghp_plainToken12345"
            assert updater._deobfuscate_token(saved["github_token"]) == "ghp_plainToken12345"

            with patch.object(updater.sys, "frozen", True, create=True):
                with pytest.raises(RuntimeError):
                    inst.apply_update_from_zip("dummy.zip", str(tmp_path))

            # SHA256SUMS exact filename lookup
            digest = "a" * 64
            sums_text = f"{digest}  Gas_Flow_Calc_V6.8.1.dmg\n"
            assert updater._parse_sha256sums_text(sums_text, "Gas_Flow_Calc_V6.8.1.dmg") == digest
            assert updater._parse_sha256sums_text(sums_text, "other.dmg") is None

            # Cross-host redirect strips Authorization header & blocks non-GitHub URL
            hdrs = {"Authorization": "Bearer secret", "User-Agent": "Test"}
            next_u, next_h = inst._advance_redirect(
                "https://api.github.com/repos/a/b/releases/assets/1",
                hdrs,
                "https://release-assets.githubusercontent.com/file.zip",
            )
            assert next_u.startswith("https://release-assets.githubusercontent.com/")
            assert "Authorization" not in next_h
            with pytest.raises(RuntimeError):
                inst._advance_redirect("https://api.github.com/x", hdrs, "https://evil.example.com/x")

    def test_update_service_requires_admin_on_apply_and_guards_destroyed_root(self):
        app = MagicMock()
        app.root.winfo_exists.return_value = False
        svc = UpdateService.__new__(UpdateService)
        svc.app = app
        svc.updater = MagicMock()
        called = []
        svc._run_on_ui(lambda: called.append(True))
        assert called == []

        with patch("services.update_service.prompt_for_admin_password", return_value=False):
            svc.apply_update("/tmp/test.zip")
        svc.updater.apply_update_from_zip.assert_not_called()

    def test_local_zip_not_verified_against_unrelated_cached_asset_and_url_hardening(self, tmp_path):
        local_zip = tmp_path / "manual_patch.zip"
        local_zip.write_bytes(b"zip-bytes")

        svc = UpdateService.__new__(UpdateService)
        svc.app = MagicMock()
        svc.last_download_path = str(tmp_path / "Gas_Flow_Calc_V6.8.1.dmg")
        svc._last_asset_info = {"name": "Gas_Flow_Calc_V6.8.1.dmg", "expected_sha256": "0" * 64}
        svc.updater = MagicMock()
        svc.updater.apply_update_from_zip.return_value = {"backup_dir": None}

        with patch("services.update_service.messagebox"), \
             patch.object(updater.sys, "frozen", False, create=True):
            svc._apply_update(str(local_zip))

        svc.updater._verify_file_hash.assert_not_called()
        assert local_zip.exists()

        for bad in (
            "https://evil.com\\@github.com/org/repo",
            "https://user:pass@github.com/org/repo",
            "https://github.com:8443/org/repo",
        ):
            with pytest.raises(RuntimeError):
                updater.Updater._validate_github_url(bad)

        ctrl = GasFlowController()
        rows = ctrl.get_results_table_data(
            {"error": "err", "phase_info": None, "erosion_velocity": None, "empirical": None},
            TARGET_MIN_DIAMETER,
            {},
        )
        assert len(rows) >= 1
