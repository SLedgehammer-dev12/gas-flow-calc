import io
import os
import tempfile
import tkinter as tk
from tkinter import ttk
from unittest.mock import MagicMock, patch
import zipfile
from urllib.request import Request

import pytest

import auth
import updater as updater_mod
from controllers import GasFlowController
from target_utils import TARGET_MAX_LENGTH, TARGET_MIN_DIAMETER, TARGET_PRESSURE_DROP
from tests.conftest import requires_tk
from theme_manager import ThemeManager
from ui.graphs import clear_graphs, show_graphs
from ui.view_3d import build_3d_pipeline_figure, clear_3d_pipeline, show_3d_pipeline
from ui.widgets import ToolTip, ValidatedEntry


@requires_tk
def test_validated_entry_validate_now_and_theme_styles():
    root = tk.Tk()
    root.withdraw()
    try:
        app_stub = MagicMock()
        app_stub.root = root
        app_stub.refresh_schematic = MagicMock()
        app_stub.log_message = MagicMock()
        tm = ThemeManager(app_stub)
        tm.current_theme = "dark"
        tm.setup_styles()

        var = tk.StringVar(value="10")
        entry = ValidatedEntry(
            root, textvariable=var, validation_type="float",
            min_value=1.0, max_value=20.0, allow_zero=False, allow_negative=False,
        )
        assert entry.validate_now() is True
        assert str(entry.cget("style")) == "TEntry"

        var.set("-5")
        assert entry.validate_now() is False
        assert str(entry.cget("style")) == "Error.TEntry"
    finally:
        root.destroy()


@requires_tk
def test_tooltip_preserves_existing_bindings_and_handles_destroyed_widget():
    root = tk.Tk()
    root.withdraw()
    try:
        btn = ttk.Button(root, text="Test")
        btn.bind("<Enter>", lambda e: None)
        btn.bind("<Leave>", lambda e: None)
        enter_before = btn.bind("<Enter>").strip()
        leave_before = btn.bind("<Leave>").strip()
        assert enter_before and leave_before

        tip = ToolTip(btn, "Helpful tip")
        enter_after = btn.bind("<Enter>").strip()
        leave_after = btn.bind("<Leave>").strip()
        assert enter_before in enter_after
        assert leave_before in leave_after
        assert len(enter_after.splitlines()) >= 2
        assert len(leave_after.splitlines()) >= 2

        btn.destroy()
        tip.showtip()  # Must not raise TclError on destroyed widget
    finally:
        root.destroy()


def test_3d_pipeline_resamples_two_points_and_marks_two_phase():
    res = {
        "selected_pipe": {"nominal": "6", "schedule": "40", "OD_mm": 168.3},
        "phase_info": {"transition_to_two_phase_m": 45.0},
        "profile_data": {
            "distance": [0.0, 100.0],
            "pressure": [50e5, 45e5],
            "velocity": [10.0, 12.0],
        },
    }
    for theme in ("light", "dark", "contrast"):
        fig, ax = build_3d_pipeline_figure(res, metric="pressure", theme=theme)
        assert fig is not None
        assert len(ax.collections) >= 1
        fig.clear()


@requires_tk
def test_clear_graphs_and_3d_pipeline_and_single_point_profile():
    root = tk.Tk()
    root.withdraw()
    try:
        gframe = ttk.Frame(root)
        single = {
            "profile_data": {
                "distance": [0.0],
                "pressure": [50e5],
                "velocity": [10.0],
            }
        }
        show_graphs(gframe, single)
        assert len(gframe.winfo_children()) > 0
        clear_graphs(gframe)
        assert gframe.winfo_children() == []

        vframe = ttk.Frame(root)
        show_3d_pipeline(vframe, single)
        assert getattr(vframe, "_active_3d_fig", None) is not None
        clear_3d_pipeline(vframe)
        assert getattr(vframe, "_active_3d_fig", None) is None
        assert len(vframe.winfo_children()) == 1  # placeholder label
    finally:
        root.destroy()


def test_controller_ball_valve_kv_zero_barg_and_localized_rows():
    ctrl = GasFlowController()
    state = {
        "gas_components": {"METHANE": 100},
        "comp_type": "Mol %",
        "p_in": 20, "p_unit": "Barg",
        "t_val": 25, "t_unit": "°C",
        "flow_val": 5000, "flow_unit": "Sm3/h",
        "calc_target": TARGET_PRESSURE_DROP,
        "thermo_model": "CoolProp (High Accuracy EOS)",
        "flow_type": "Sıkıştırılabilir",
        "material": "API 5L Grade B",
        "len_val": 500,
        "diam_val": 100,
        "thick_val": 5,
        "ball_valve_kv": 200,
        "fitting_counts": {"90° Dirsek": 2, "Küresel Vana (Tam Açık)": 1},
    }
    inputs, errors = ctrl.prepare_inputs(state)
    assert errors is None
    assert inputs["ball_valve_count"] == 1
    assert inputs["ball_valve_kv"] == 200.0
    assert inputs["base_k"] > 0

    state_max_len = dict(state, calc_target=TARGET_MAX_LENGTH, target_p_val=0, target_p_unit="Barg")
    inputs_ml, errors_ml = ctrl.prepare_inputs(state_max_len)
    assert errors_ml is None
    assert inputs_ml["P_out_target"] == pytest.approx(101325.0)

    mock_result = {
        "selected_pipe": {"nominal": "6", "schedule": "40", "OD_mm": 168.3, "D_inner_mm": 154.08, "t_mm": 7.11},
        "velocity_out": 15.0,
        "max_vel": 20.0,
        "velocity_status": "Uygun",
        "velocity_status_code": "ok",
        "pressure_clamped": True,
        "alternatives": {
            "thicker": {
                "pipe": {"nominal": "6", "schedule": "80", "OD_mm": 168.3, "D_inner_mm": 146.36, "t_mm": 10.97},
                "result": {"velocity_out": 16.5},
                "note_key": "alt_thicker",
                "note": "Daha Kalın",
            }
        },
        "phase_info": {"phase": "gas", "warning_level": "ok"},
    }
    rows = ctrl.get_results_table_data(mock_result, TARGET_MIN_DIAMETER, state)
    flat_text = " ".join(str(cell) for row in rows for cell in row)
    assert "1000 Pa" in flat_text


@requires_tk
@patch("auth.messagebox.showerror")
def test_password_management_dialog_requires_password_when_enforced(mock_showerror):
    root = tk.Tk()
    root.withdraw()
    try:
        dlg = auth.PasswordManagementDialog(root, require_password_change=True)
        dlg.username_var.set("newadmin")
        dlg.password_var.set("")
        dlg.password_confirm_var.set("")
        dlg._save()
        mock_showerror.assert_called_once()
        assert dlg.saved is False
        dlg.destroy()
    finally:
        root.destroy()


def test_safe_redirect_handler_strips_auth_and_blocks_external_hosts():
    handler = updater_mod._SafeRedirectHandler()
    req = Request("https://api.github.com/repos/a/b/releases/latest", headers={"Authorization": "Bearer secret"})
    req.add_unredirected_header("Authorization", "Bearer secret")

    redirected = handler.redirect_request(
        req, None, 302, "Found", {},
        "https://release-assets.githubusercontent.com/file.zip",
    )
    assert redirected is not None
    assert "Authorization" not in redirected.headers
    assert "Authorization" not in redirected.unredirected_hdrs

    with pytest.raises(RuntimeError):
        handler.redirect_request(req, None, 302, "Found", {}, "https://evil.example.com/payload.zip")


def test_apply_update_from_zip_rejects_actual_decompressed_bomb(monkeypatch):
    monkeypatch.setattr(updater_mod, "_MAX_ZIP_UNCOMPRESSED_BYTES", 100)
    with tempfile.TemporaryDirectory() as tmpdir:
        zip_path = os.path.join(tmpdir, "update.zip")
        target_dir = os.path.join(tmpdir, "app")
        os.makedirs(target_dir, exist_ok=True)
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("big.txt", "A" * 512)

        upd = updater_mod.Updater()
        with pytest.raises(RuntimeError, match="maksimum izin verilen boyutu asiyor"):
            upd.apply_update_from_zip(zip_path, target_dir)


def test_apply_update_from_zip_streaming_guard_catches_oversized_stream(monkeypatch):
    monkeypatch.setattr(updater_mod, "_MAX_ZIP_UNCOMPRESSED_BYTES", 100)
    with tempfile.TemporaryDirectory() as tmpdir:
        zip_path = os.path.join(tmpdir, "small_header.zip")
        target_dir = os.path.join(tmpdir, "app")
        os.makedirs(target_dir, exist_ok=True)
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_STORED) as zf:
            zf.writestr("payload.txt", "A" * 50)

        # Simulate a spoofed stream yielding more bytes than declared header size
        orig_open = zipfile.ZipFile.open

        def oversized_open(self, name, mode="r", pwd=None):
            return io.BytesIO(b"B" * 150)

        monkeypatch.setattr(zipfile.ZipFile, "open", oversized_open)
        upd = updater_mod.Updater()
        with pytest.raises(RuntimeError, match="maksimum izin verilen boyutu asiyor"):
            upd.apply_update_from_zip(zip_path, target_dir)
