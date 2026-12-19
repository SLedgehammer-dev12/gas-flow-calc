import os
import subprocess
import sys
import threading
from tkinter import messagebox, filedialog
from app_paths import get_config_path, get_install_dir, load_config, save_config
from auth import prompt_for_admin_password
from release_metadata import APP_VERSION
from translations import t
from updater import Updater


class UpdateService:
    def __init__(self, app):
        self.app = app
        self.last_download_path = None
        self._last_asset_info = None
        self._busy_lock = threading.RLock()
        self.updater = Updater(self.app.log_message)

    def _get_busy_lock(self):
        lock = getattr(self, "_busy_lock", None)
        if lock is None:
            lock = threading.RLock()
            self._busy_lock = lock
        return lock

    def _run_on_ui(self, fn):
        root = getattr(self.app, "root", None)
        if root is not None and hasattr(root, "after"):
            try:
                if hasattr(root, "winfo_exists") and not root.winfo_exists():
                    return
                root.after(0, fn)
                return
            except Exception:
                return
        fn()

    def silent_check(self, async_mode=False):
        if async_mode:
            threading.Thread(target=self.silent_check, kwargs={"async_mode": False}, daemon=True).start()
            return
        try:
            if getattr(self.updater, "private_repo", False) and not self.updater.github_token:
                self.app.log_message(t("update_private_repo_skip"), level="INFO")
                return
            info = self.updater.check_for_update(current_version=APP_VERSION)
            if info and info.get("has_update"):
                self.app.log_message(f"{t('update_new_version')}: {info['latest_version']}")
        except Exception as e:
            self.app.log_message(f"Silent update check failed: {e}", level="WARNING")

    def check(self, async_mode=False):
        lock = self._get_busy_lock()
        if async_mode:
            if not lock.acquire(blocking=False):
                return
            self.app.log_message(t("update_checking"))
            def _worker():
                try:
                    info = self.updater.check_for_update(current_version=APP_VERSION)
                    self._run_on_ui(lambda: self._handle_check_result(info, async_mode=True))
                except Exception as e:
                    err = str(e)
                    self._run_on_ui(lambda: messagebox.showerror(t("dialog_error"), err))
                finally:
                    lock.release()
            threading.Thread(target=_worker, daemon=True).start()
            return
        with lock:
            try:
                self.app.log_message(t("update_checking"))
                info = self.updater.check_for_update(current_version=APP_VERSION)
                self._handle_check_result(info, async_mode=False)
            except Exception as e:
                messagebox.showerror(t("dialog_error"), str(e))

    def _handle_check_result(self, info, async_mode=False):
        if not info:
            messagebox.showinfo(t("dialog_update"), t("update_config_error"))
            return
        if info["has_update"]:
            body = info.get('body', '')
            preview = (body[:500] + ('...' if len(body) > 500 else '')) if body else 'N/A'
            msg = (
                f"{t('update_new_version')}: {info['latest_version']}\n\n"
                f"{t('update_changes')}: {preview}\n\n"
                f"{t('update_download_ask')}"
            )
            if messagebox.askyesno(t("update_available"), msg):
                self.download_latest(async_mode=async_mode)
        else:
            messagebox.showinfo(t("dialog_update"), t("update_up_to_date"))

    def download_latest(self, async_mode=False):
        lock = self._get_busy_lock()
        if async_mode:
            if not lock.acquire(blocking=False):
                return
            def _fetch_info():
                try:
                    asset_info = self.updater.get_latest_asset_info()
                    self._run_on_ui(lambda: self._prompt_and_download(asset_info, async_mode=True))
                except Exception as e:
                    err = str(e)
                    self._run_on_ui(lambda: messagebox.showerror(t("dialog_error"), err))
                finally:
                    lock.release()
            threading.Thread(target=_fetch_info, daemon=True).start()
            return
        with lock:
            try:
                asset_info = self.updater.get_latest_asset_info()
                self._prompt_and_download(asset_info, async_mode=False)
            except Exception as e:
                messagebox.showerror(t("dialog_error"), str(e))

    def _prompt_and_download(self, asset_info, async_mode=False):
        if not asset_info:
            messagebox.showinfo(t("dialog_info"), t("update_no_asset"))
            return
        self._last_asset_info = asset_info
        filename = self._get_filename(asset_info)
        ext = os.path.splitext(filename or "")[1].lower()
        if ext == ".dmg":
            default_ext = ".dmg"
            filetypes = [("DMG files", "*.dmg"), ("All files", "*.*")]
        elif ext == ".exe":
            default_ext = ".exe"
            filetypes = [("Exe files", "*.exe"), ("All files", "*.*")]
        else:
            default_ext = ext or ".zip"
            filetypes = [("Zip files", "*.zip"), ("Exe files", "*.exe"), ("DMG files", "*.dmg"), ("All files", "*.*")]
        save_path = filedialog.asksaveasfilename(
            initialfile=filename or "Gas_Flow_Calc_Update.zip",
            defaultextension=default_ext,
            filetypes=filetypes,
        )
        if not save_path:
            self.app.log_message(t("update_download_cancelled"), level="INFO")
            return

        self.app.log_message(t("update_downloading"))
        if async_mode:
            lock = self._get_busy_lock()
            if not lock.acquire(blocking=False):
                return
            def _dl_worker():
                try:
                    asset_path = self.updater.download_latest_asset(destination_path=save_path)
                    self._run_on_ui(lambda: self._handle_downloaded(asset_path))
                except Exception as e:
                    err = str(e)
                    self._run_on_ui(lambda: messagebox.showerror(t("dialog_error"), err))
                finally:
                    lock.release()
            threading.Thread(target=_dl_worker, daemon=True).start()
        else:
            asset_path = self.updater.download_latest_asset(destination_path=save_path)
            self._handle_downloaded(asset_path)

    def _handle_downloaded(self, asset_path):
        if asset_path:
            self.last_download_path = asset_path
            if asset_path.lower().endswith(".zip"):
                if getattr(sys, "frozen", False):
                    messagebox.showwarning(
                        t("dialog_info"),
                        t("update_frozen_zip_blocked"),
                    )
                    self._open_folder(asset_path)
                    return
                if messagebox.askyesno(t("dialog_info"),
                    f"{t('update_downloaded')}: {asset_path}\n\n{t('update_apply_ask')}"):
                    if not prompt_for_admin_password(self.app.root):
                        return
                    self._apply_update(asset_path)
                else:
                    messagebox.showinfo(t("dialog_info"), t("update_later"))
            else:
                msg = f"{t('update_downloaded')}: {asset_path}\n\n{t('update_exe_ready')}\n\n{t('update_open_folder_ask')}"
                if messagebox.askyesno(t("dialog_info"), msg):
                    self._open_folder(asset_path)
        else:
            messagebox.showinfo(t("dialog_info"), t("update_no_asset"))

    def _get_filename(self, asset_info):
        return asset_info.get("name", None)

    def _open_path(self, path):
        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", path])
            elif sys.platform == "win32":
                os.startfile(path)
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as e:
            if hasattr(self.app, "log_message"):
                self.app.log_message(f"Dosya/klasor acilamadi ({path}): {e}", level="WARNING")

    def _open_folder(self, filepath):
        folder = os.path.dirname(os.path.abspath(filepath))
        self._open_path(folder)

    def open_config(self):
        if not prompt_for_admin_password(self.app.root):
            return
        cfg_path = get_config_path()
        if not os.path.exists(cfg_path):
            save_config(load_config())
        if os.path.exists(cfg_path):
            self._open_path(cfg_path)
        else:
            messagebox.showinfo(t("dialog_info"), t("config_not_found").format(path=cfg_path))

    def apply_update_from_file(self):
        if getattr(sys, "frozen", False):
            messagebox.showwarning(t("dialog_info"), t("update_frozen_zip_blocked"))
            return
        if not prompt_for_admin_password(self.app.root):
            return
        path = filedialog.askopenfilename(filetypes=[("Zip Files", "*.zip")])
        if not path:
            return
        self._apply_update(path)

    def _apply_update(self, zip_path):
        if getattr(sys, "frozen", False):
            messagebox.showwarning(t("update_error_title"), t("update_frozen_zip_blocked"))
            return
        with self._get_busy_lock():
            try:
                asset_info = getattr(self, "_last_asset_info", None)
                last_dl = getattr(self, "last_download_path", None)
                if (
                    asset_info
                    and asset_info.get("expected_sha256")
                    and last_dl
                    and os.path.abspath(zip_path) == os.path.abspath(last_dl)
                ):
                    self.updater._verify_file_hash(zip_path, asset_info)
                target_dir = get_install_dir()
                info = self.updater.apply_update_from_zip(zip_path, target_dir)
                backup = info.get("backup_dir") if info else None
                msg = t("update_applied_msg")
                if backup:
                    msg += f"\n\n{t('update_backup_label')}: {backup}"
                messagebox.showinfo(t("dialog_update"), msg)
            except Exception as e:
                messagebox.showerror(t("update_error_title"), str(e))

    def apply_update(self, zip_path):
        if not prompt_for_admin_password(self.app.root):
            return
        self._apply_update(zip_path)
