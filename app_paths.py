import json
import os
import sys
import shutil
import tempfile


APP_DIR_NAME = "Gas Flow Calc"
_LEGACY_APP_DIR_NAMES = ["Gas Flow Calc V6.1"]
_SENSITIVE_MIGRATION_KEYS = {
    "github_token",
    "repo",
    "require_sha256",
    "exclude_on_apply",
    "app_subdir_in_zip",
    "private_repo",
    "update_mode",
    "branch",
    "version_source_path",
    "version_regex",
    "asset_name_regex",
}


def get_app_data_base_dir():
    local = os.environ.get("LOCALAPPDATA")
    appdata = os.environ.get("APPDATA")
    if local or appdata:
        return local or appdata
    if sys.platform == "darwin":
        return os.path.join(os.path.expanduser("~"), "Library", "Application Support")
    return os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")


def get_install_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_app_data_dir():
    base_dir = get_app_data_base_dir()
    path = os.path.join(base_dir, APP_DIR_NAME)
    os.makedirs(path, exist_ok=True)
    if os.name == "posix":
        try:
            os.chmod(path, 0o700)
        except OSError:
            pass
    return path


def _get_legacy_app_data_dir(old_name):
    base_dir = get_app_data_base_dir()
    return os.path.join(base_dir, old_name)


_MIGRATED_DIRS = set()


def _migrate_legacy_app_data():
    """Migrate config and session from old versioned app-data dirs to the stable dir."""
    new_dir = get_app_data_dir()
    normalized_new = os.path.normcase(os.path.abspath(new_dir))
    if normalized_new in _MIGRATED_DIRS:
        return
    new_cfg = os.path.join(new_dir, "config.json")
    new_ses = os.path.join(new_dir, ".lang_change_session.json")
    for old_name in _LEGACY_APP_DIR_NAMES:
        old_dir = _get_legacy_app_data_dir(old_name)
        if not os.path.isdir(old_dir):
            continue
        if not os.path.exists(new_cfg):
            old_cfg = os.path.join(old_dir, "config.json")
            if os.path.exists(old_cfg):
                try:
                    shutil.copy2(old_cfg, new_cfg)
                    if os.name == "posix":
                        os.chmod(new_cfg, 0o600)
                except Exception:
                    pass
        if not os.path.exists(new_ses):
            old_ses = os.path.join(old_dir, ".lang_change_session.json")
            if os.path.exists(old_ses):
                try:
                    shutil.copy2(old_ses, new_ses)
                    if os.name == "posix":
                        os.chmod(new_ses, 0o600)
                except Exception:
                    pass
        break
    _MIGRATED_DIRS.add(normalized_new)


def get_config_path():
    _migrate_legacy_app_data()
    return os.path.join(get_app_data_dir(), "config.json")


def get_legacy_config_path():
    return os.path.join(get_install_dir(), "config.json")


def get_session_file_path():
    return os.path.join(get_app_data_dir(), ".lang_change_session.json")


def load_config(defaults=None):
    config = dict(defaults or {})
    config_path = get_config_path()
    candidates = [config_path, get_legacy_config_path()]
    seen = set()

    for candidate in candidates:
        normalized = os.path.normcase(os.path.abspath(candidate))
        if normalized in seen or not os.path.exists(candidate):
            continue
        seen.add(normalized)

        try:
            with open(candidate, "r", encoding="utf-8-sig") as f:
                loaded = json.load(f)
        except Exception:
            continue

        if not isinstance(loaded, dict):
            continue

        is_install_dir_migration = normalized != os.path.normcase(os.path.abspath(config_path))
        if is_install_dir_migration:
            loaded = {
                k: v for k, v in loaded.items()
                if not str(k).startswith("auth_") and k not in _SENSITIVE_MIGRATION_KEYS
            }

        config.update(loaded)

        if is_install_dir_migration:
            try:
                save_config(config)
            except Exception:
                pass

        return config

    return config


def save_config(config):
    config_path = get_config_path()
    config_dir = os.path.dirname(config_path)
    os.makedirs(config_dir, exist_ok=True)
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=config_dir, prefix=".config_", suffix=".tmp", delete=False
        ) as f:
            tmp_path = f.name
            json.dump(config, f, indent=2, ensure_ascii=False)
        if os.name == "posix":
            try:
                os.chmod(tmp_path, 0o600)
            except OSError:
                pass
        os.replace(tmp_path, config_path)
    except Exception:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise
    return config_path
