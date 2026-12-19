import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile
import base64
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

from app_paths import load_config, save_config


try:
    import ssl
except Exception:
    ssl = None


GITHUB_API_RELEASES = "https://api.github.com/repos/{repo}/releases/latest"
GITHUB_BRANCH_ZIP = "https://github.com/{repo}/archive/refs/heads/{branch}.zip"
GITHUB_RAW_FILE = "https://raw.githubusercontent.com/{repo}/{branch}/{path}"

_ALLOWED_GITHUB_HOSTS = {
    "github.com",
    "api.github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
    "codeload.github.com",
    "raw.githubusercontent.com",
}
_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_BRANCH_RE = re.compile(r"^[A-Za-z0-9_./-]+$")
_MAX_ZIP_UNCOMPRESSED_BYTES = 500 * 1024 * 1024


class _SafeRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validated_url = Updater._validate_github_url(newurl)
        new_req = super().redirect_request(req, fp, code, msg, headers, validated_url)
        if new_req is None:
            return None
        old_host = (urlparse(req.full_url).hostname or "").lower()
        new_host = (urlparse(validated_url).hostname or "").lower()
        if old_host != new_host:
            new_req.remove_header("Authorization")
            new_req.unredirected_hdrs.pop("Authorization", None)
        return new_req


def _safe_urlopen(req, timeout=60):
    return build_opener(_SafeRedirectHandler()).open(req, timeout=timeout)


urlopen = _safe_urlopen

DEFAULT_CONFIG = {
    "repo": "SLedgehammer-dev12/gas-flow-calc",
    "private_repo": False,
    "asset_name_regex": r"(gas[\s._-]*flow[\s._-]*calc).*\.(exe|zip)$",
    "update_mode": "releases",
    "branch": "main",
    "version_source_path": "",
    "version_regex": r'APP_VERSION\s*=\s*"(\d+\.\d+\.\d+)"',
    "app_subdir_in_zip": "",
    "exclude_on_apply": ["config.json", "__pycache__", ".git", "_backups"],
    "github_token": "",
}


def _load_config(log):
    try:
        config = load_config(DEFAULT_CONFIG)
        migrated = False

        if config.get("repo") in {
            "SLedgehammer-dev12/Programlar",
            "SLedgehammer-dev12/gas-flow-calc-v6-1",
            "SLedgehammer-dev12/gas-flow-calc",
        }:
            if config.get("repo") != DEFAULT_CONFIG["repo"]:
                config["repo"] = DEFAULT_CONFIG["repo"]
                migrated = True
            if config.get("private_repo") != DEFAULT_CONFIG["private_repo"]:
                config["private_repo"] = DEFAULT_CONFIG["private_repo"]
                migrated = True

        if config.get("repo") == DEFAULT_CONFIG["repo"] and config.get("update_mode") == "branch":
            config["update_mode"] = DEFAULT_CONFIG["update_mode"]
            config["asset_name_regex"] = DEFAULT_CONFIG["asset_name_regex"]
            config["branch"] = DEFAULT_CONFIG["branch"]
            config["version_source_path"] = DEFAULT_CONFIG["version_source_path"]
            migrated = True

        if config.get("repo") == DEFAULT_CONFIG["repo"] and config.get("asset_name_regex") != DEFAULT_CONFIG["asset_name_regex"]:
            config["asset_name_regex"] = DEFAULT_CONFIG["asset_name_regex"]
            migrated = True

        if config.get("repo") == DEFAULT_CONFIG["repo"] and config.get("private_repo") != DEFAULT_CONFIG["private_repo"]:
            config["private_repo"] = DEFAULT_CONFIG["private_repo"]
            migrated = True

        if migrated:
            save_config(config)

        return config
    except Exception as e:
        if log:
            log(f"Guncelleme yapilandirmasi okunamadi: {e}", level="WARNING")
        return dict(DEFAULT_CONFIG)


def _semver_tuple(v: str):
    match = re.match(r"^v?(\d+)\.(\d+)\.(\d+)", v.strip())
    if not match:
        return (0, 0, 0)
    return tuple(int(part) for part in match.groups())


def _parse_sha256_from_body(body: str) -> str | None:
    match = re.search(r"(?i)SHA-?256:\s*([0-9a-fA-F]{64})", body or "")
    if match:
        return match.group(1).lower()
    return None


try:
    import win32crypt
    _DPAPI_AVAILABLE = True
except ImportError:
    _DPAPI_AVAILABLE = False

TOKEN_OBFUSCATION_KEY = 0xA3

_FERNET_KEY = None


def _get_machine_seed() -> bytes:
    host = os.uname().nodename if hasattr(os, "uname") else os.environ.get("COMPUTERNAME", "unknown")
    user = os.environ.get("USER", os.environ.get("USERNAME", "unknown"))
    return f"{host}::{user}::GasFlowCalc".encode("utf-8")


def _get_fernet_key() -> bytes | None:
    global _FERNET_KEY
    if _FERNET_KEY is not None:
        return _FERNET_KEY
    if _DPAPI_AVAILABLE:
        return None
    try:
        from cryptography.fernet import Fernet
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

        seed = _get_machine_seed()
        kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=b"GasFlowCalc-Fernet-v1", iterations=200_000)
        key = base64.urlsafe_b64encode(kdf.derive(seed))
        _FERNET_KEY = key
        return key
    except Exception:
        return None


def _is_xor_encrypted(data: str) -> bool:
    try:
        raw = bytes.fromhex(data)
        return len(raw) > 0 and raw[0] ^ 0xA3 < 128
    except Exception:
        return False


def _obfuscate_token(token: str) -> str:
    if not token:
        return ""
    if _DPAPI_AVAILABLE:
        try:
            blob = win32crypt.CryptProtectData(
                token.encode("utf-8"),
                "GasFlowCalc GitHub Token",
                None, None, None, 0,
            )
            return blob.hex()
        except Exception:
            pass
    fernet_key = _get_fernet_key()
    if fernet_key is not None:
        try:
            from cryptography.fernet import Fernet
            f = Fernet(fernet_key)
            return f.encrypt(token.encode("utf-8")).decode("utf-8")
        except Exception:
            pass
    encoded = token.encode("utf-8")
    obf = bytes(b ^ TOKEN_OBFUSCATION_KEY for b in encoded)
    return obf.hex()


def _deobfuscate_token(obfuscated: str) -> str:
    if not obfuscated:
        return ""
    if _DPAPI_AVAILABLE:
        try:
            blob = bytes.fromhex(obfuscated)
            desc = win32crypt.CryptUnprotectData(blob, None, None, None, 0)
            return desc[1].decode("utf-8")
        except Exception:
            pass
    fernet_key = _get_fernet_key()
    if fernet_key is not None:
        try:
            from cryptography.fernet import InvalidToken
            try:
                from cryptography.fernet import Fernet
                f = Fernet(fernet_key)
                return f.decrypt(obfuscated.encode("utf-8")).decode("utf-8")
            except (InvalidToken, Exception):
                pass
        except Exception:
            pass
    try:
        obf = bytes.fromhex(obfuscated)
        if _is_xor_encrypted(obfuscated):
            deobf = bytes(b ^ TOKEN_OBFUSCATION_KEY for b in obf)
            return deobf.decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        pass
    try:
        obf = bytes.fromhex(obfuscated)
        deobf = bytes(b ^ TOKEN_OBFUSCATION_KEY for b in obf)
        return deobf.decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return ""


class Updater:
    def __init__(self, log_callback=None):
        self.log = log_callback or (lambda msg, level="INFO": None)
        self.config = _load_config(self.log)
        self.repo = self.config.get("repo", "")
        if self.repo and not _REPO_RE.match(self.repo):
            raise ValueError(f"Gecersiz repo yapilandirmasi: {self.repo}")
        self.asset_name_regex = self.config.get("asset_name_regex", r"\.zip$")
        self.private_repo = bool(self.config.get("private_repo", False))
        self.update_mode = self.config.get("update_mode", "releases")
        self.branch = self.config.get("branch", "main")
        if self.branch and (not _BRANCH_RE.match(self.branch) or ".." in self.branch):
            raise ValueError(f"Gecersiz branch yapilandirmasi: {self.branch}")
        self.version_source_path = self.config.get("version_source_path", "")
        self.version_regex = self.config.get("version_regex", r'APP_VERSION\s*=\s*"(\d+\.\d+\.\d+)"')
        self.app_subdir_in_zip = self.config.get("app_subdir_in_zip", "")
        self.exclude_on_apply = set(self.config.get("exclude_on_apply", []))
        self.github_token = self.config.get("github_token") or ""
        if self.github_token:
            self.github_token = _deobfuscate_token(self.github_token)
        if not self.github_token:
            self.github_token = os.environ.get("GITHUB_TOKEN") or ""
        self.last_update_info = None

    @staticmethod
    def _validate_github_url(url: str) -> str:
        if not url or not isinstance(url, str) or any(ch in url for ch in ("\r", "\n", "\x00")):
            raise RuntimeError(f"Guvenlik: Gecersiz guncelleme URL'si: {url}")
        parsed = urlparse(url.strip())
        host = (parsed.hostname or "").lower()
        if parsed.scheme.lower() != "https" or host not in _ALLOWED_GITHUB_HOSTS:
            raise RuntimeError(f"Guvenlik: Izin verilmeyen guncelleme URL'si: {url}")
        return url.strip()

    def _headers(self, accept: str | None = None, include_auth: bool = True):
        headers = {"User-Agent": "GasFlowCalc-Updater"}
        if accept:
            headers["Accept"] = accept
        if include_auth and self.github_token:
            headers["Authorization"] = f"Bearer {self.github_token}"
        for k, v in headers.items():
            if any(ch in str(k) or ch in str(v) for ch in ("\r", "\n", "\x00")):
                raise ValueError("Gecersiz HTTP header karakteri.")
        return headers

    def _clear_invalid_public_token(self):
        if self.private_repo or not self.github_token:
            return False

        self.log(
            "Public repo icin gecersiz GitHub token temizleniyor; istek kimliksiz tekrar denenecek.",
            level="WARNING",
        )
        self.github_token = ""

        if self.config.get("github_token"):
            self.config["github_token"] = ""
            try:
                save_config(self.config)
            except Exception as e:
                self.log(f"Gecersiz GitHub token temizlenemedi: {e}", level="WARNING")

        return True

    def _format_request_error(self, error):
        if isinstance(error, HTTPError):
            if error.code == 404 and not self.github_token:
                return (
                    "GitHub release bilgisine erisilemedi. "
                    "Repo private oldugu icin local config icinde 'github_token' tanimlanmali."
                )
            if error.code == 404:
                return "GitHub release veya asset bulunamadi (HTTP 404)."
            if error.code == 401:
                return "GitHub token gecersiz veya yetkisiz (HTTP 401)."
            if error.code == 403:
                return "GitHub erisimi reddedildi veya rate limit asildi (HTTP 403)."
        if ssl is None:
            return (
                "Python SSL calisma zamani kullanilamiyor. Guncelleyici HTTPS baglantisi icin "
                "Windows ag katmanina veya harici tarayici/manuel indirmeye dusurulmelidir."
            )
        if isinstance(error, URLError) and self._is_ssl_verification_error(error):
            return (
                "SSL sertifika zinciri dogrulanamadi. Kurumsal ag SSL denetimi veya "
                "eksik sertifika zinciri nedeniyle Python/OpenSSL GitHub baglantisini reddetti."
            )
        return str(error)

    def _is_ssl_verification_error(self, error):
        reason = getattr(error, "reason", error)
        ssl_cert_error = getattr(ssl, "SSLCertVerificationError", None)
        if ssl_cert_error and isinstance(reason, ssl_cert_error):
            return True
        text = str(reason or error)
        return (
            "CERTIFICATE_VERIFY_FAILED" in text
            or "Missing Authority Key Identifier" in text
            or "No module named '_ssl'" in text
        )

    @staticmethod
    def _ps_quote(value: str):
        return "'" + str(value).replace("'", "''") + "'"

    def _powershell_headers(self, headers):
        items = []
        for key, value in headers.items():
            if key.lower() == "authorization":
                items.append(f"{self._ps_quote(key)}=$env:GFC_AUTH_HEADER")
            else:
                items.append(f"{self._ps_quote(key)}={self._ps_quote(value)}")
        return "@{" + ";".join(items) + "}"

    def _powershell_env(self, headers: dict):
        auth_val = headers.get("Authorization")
        if not auth_val:
            return None
        env = dict(os.environ)
        env["GFC_AUTH_HEADER"] = auth_val
        return env

    def _powershell_fetch_text(self, url: str, headers: dict, timeout: int):
        url = self._validate_github_url(url)
        command = (
            "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; "
            "$ProgressPreference='SilentlyContinue'; "
            f"$headers={self._powershell_headers(headers)}; "
            "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; "
            f"$response=Invoke-WebRequest -Uri {self._ps_quote(url)} "
            f"-Headers $headers -TimeoutSec {int(timeout)}; "
            "$response.Content"
        )
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=self._powershell_env(headers),
            timeout=max(30, int(timeout) + 15),
            check=True,
        )
        return result.stdout

    def _powershell_download_to_path(self, url: str, headers: dict, destination_path: str, timeout: int):
        url = self._validate_github_url(url)
        command = (
            "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; "
            "$ProgressPreference='SilentlyContinue'; "
            f"$headers={self._powershell_headers(headers)}; "
            f"Invoke-WebRequest -Uri {self._ps_quote(url)} "
            f"-Headers $headers -TimeoutSec {int(timeout)} -OutFile {self._ps_quote(destination_path)}"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=self._powershell_env(headers),
            timeout=max(60, int(timeout) + 30),
            check=True,
        )

    @staticmethod
    def _curl_stdin_config(headers: dict) -> str:
        lines = []
        for key, value in headers.items():
            safe_val = f"{key}: {value}".replace("\\", "\\\\").replace('"', '\\"')
            lines.append(f'header = "{safe_val}"')
        return "\n".join(lines) + ("\n" if lines else "")

    def _curl_fetch_text(self, url: str, timeout: int, headers: dict | None = None):
        url = self._validate_github_url(url)
        if headers is None:
            headers = self._headers()
        command = [
            "curl", "--silent", "--show-error", "--fail",
            "--proto", "=https", "--tlsv1.2",
            "--max-time", str(int(timeout)),
            "--config", "-",
            "--", url,
        ]
        result = subprocess.run(
            command,
            input=self._curl_stdin_config(headers),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=max(30, int(timeout) + 15),
            check=True,
        )
        return result.stdout

    def _curl_download_to_path(self, url: str, destination_path: str, timeout: int, headers: dict | None = None):
        url = self._validate_github_url(url)
        if headers is None:
            headers = self._headers()
        command = [
            "curl", "--silent", "--show-error", "--fail",
            "--proto", "=https", "--tlsv1.2",
            "--max-time", str(int(timeout)),
            "--config", "-",
            "--output", destination_path,
            "--", url,
        ]
        subprocess.run(
            command,
            input=self._curl_stdin_config(headers),
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=max(60, int(timeout) + 30),
            check=True,
        )

    def _curl_available(self):
        try:
            subprocess.run(
                ["curl", "--version"],
                capture_output=True,
                timeout=5,
                check=True,
            )
            return True
        except Exception:
            return False

    def _read_url_text(self, url: str, accept: str | None = None, timeout: int = 10):
        url = self._validate_github_url(url)
        headers = self._headers(accept)
        if ssl is None:
            if os.name == "nt":
                self.log(
                    "Python SSL kullanilamiyor; Windows ag katmani ile istek gonderiliyor.",
                    level="WARNING",
                )
                return self._powershell_fetch_text(url, headers, timeout)
            if self._curl_available():
                self.log(
                    "Python SSL kullanilamiyor; curl ile istek gonderiliyor.",
                    level="WARNING",
                )
                return self._curl_fetch_text(url, timeout, headers)
            raise RuntimeError(self._format_request_error(RuntimeError("No module named '_ssl'")))

        req = Request(url, headers=headers)
        try:
            with urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="ignore")
        except HTTPError as error:
            if error.code == 401 and self._clear_invalid_public_token():
                return self._read_url_text(url, accept=accept, timeout=timeout)
            raise
        except URLError as error:
            if os.name == "nt" and self._is_ssl_verification_error(error):
                self.log(
                    "Python SSL dogrulamasi basarisiz oldu; Windows ag katmani ile tekrar deneniyor.",
                    level="WARNING",
                )
                return self._powershell_fetch_text(url, headers, timeout)
            if self._is_ssl_verification_error(error) and self._curl_available():
                self.log(
                    "Python SSL dogrulamasi basarisiz oldu; curl ile tekrar deneniyor.",
                    level="WARNING",
                )
                return self._curl_fetch_text(url, timeout, headers)
            raise

    def _default_download_path(self, file_name: str):
        tmp_dir = os.path.join(tempfile.gettempdir(), "gas_flow_calc_updates")
        os.makedirs(tmp_dir, exist_ok=True)
        safe_name = os.path.basename(file_name) or "update.bin"
        return os.path.join(tmp_dir, safe_name)

    def _get_selected_release_asset(self, assets):
        pattern = re.compile(self.asset_name_regex, re.IGNORECASE)
        matching_assets = [asset for asset in assets if pattern.search(asset.get("name", ""))]
        candidates = matching_assets or assets
        if not candidates:
            return None

        def sort_key(asset):
            name = asset.get("name", "").lower()
            if name.endswith(".exe"):
                return (0, name)
            if name.endswith(".zip"):
                return (1, name)
            return (2, name)

        return sorted(candidates, key=sort_key)[0]

    def check_for_update(self, current_version: str):
        if not self.repo:
            self.log("GitHub repo bilgisi yapilandirmada yok.", level="WARNING")
            return None

        if self.update_mode == "branch":
            if not self.version_source_path:
                self.log("Branch modu icin 'version_source_path' gerekli.", level="ERROR")
                return None

            quoted_path = quote(self.version_source_path, safe="/")
            raw_url = GITHUB_RAW_FILE.format(repo=self.repo, branch=self.branch, path=quoted_path)
            try:
                content = self._read_url_text(raw_url, timeout=10)
            except Exception as e:
                self.log(f"Surum bilgisi alinamadi: {e}", level="ERROR")
                return None

            match = re.search(self.version_regex, content)
            latest_tag = match.group(1) if match else "0.0.0"
            latest = _semver_tuple(latest_tag)
            current = _semver_tuple(current_version)
            return {
                "has_update": latest > current,
                "latest_version": latest_tag,
                "body": f"Branch: {self.branch} (dosya: {self.version_source_path})",
                "assets": [],
            }

        url = GITHUB_API_RELEASES.format(repo=self.repo)
        try:
            content = self._read_url_text(url, accept="application/vnd.github+json", timeout=10)
            data = json.loads(content)
        except (URLError, HTTPError) as e:
            self.log(f"GitHub API erisim hatasi: {self._format_request_error(e)}", level="ERROR")
            return None
        except Exception as e:
            self.log(f"Bilinmeyen hata: {e}", level="ERROR")
            return None

        latest_tag = data.get("tag_name") or data.get("name") or "0.0.0"
        latest = _semver_tuple(latest_tag)
        current = _semver_tuple(current_version)
        body = data.get("body", "")
        info = {
            "has_update": latest > current,
            "latest_version": latest_tag,
            "body": body,
            "assets": data.get("assets", []),
            "expected_sha256": _parse_sha256_from_body(body),
        }
        self.last_update_info = info
        return info

    def get_latest_asset_info(self):
        if not self.repo:
            raise RuntimeError("GitHub repo yapilandirilmadi.")

        if self.update_mode == "branch":
            return {
                "name": f"{self.repo.split('/')[-1]}-{self.branch}.zip",
                "browser_download_url": GITHUB_BRANCH_ZIP.format(repo=self.repo, branch=self.branch),
            }

        info = self.check_for_update(current_version="0.0.0")
        if not info:
            return None

        chosen = self._get_selected_release_asset(info.get("assets", []))
        if not chosen:
            return None
        return chosen

    def download_latest_asset(self, destination_path=None):
        if not self.repo:
            raise RuntimeError("GitHub repo yapilandirilmadi.")

        asset_info = self.get_latest_asset_info()
        if not asset_info:
            return None

        file_name = asset_info.get("name") or "update.bin"
        browser_download_url = asset_info.get("browser_download_url")
        if not browser_download_url:
            return None
        browser_download_url = self._validate_github_url(browser_download_url)

        expected_size = asset_info.get("size")
        content_type = asset_info.get("content_type", "")
        if self.last_update_info and self.last_update_info.get("expected_sha256"):
            asset_info["expected_sha256"] = self.last_update_info["expected_sha256"]

        self.log(f"Indirme basliyor: {file_name}")
        file_path = destination_path or self._default_download_path(file_name)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        def _download_once():
            req = Request(browser_download_url, headers=self._headers())
            with urlopen(req, timeout=60) as resp:
                data = resp.read()
                if expected_size and len(data) != int(expected_size):
                    raise RuntimeError(
                        f"Indirilen dosya boyutu uyumsuz: alinan={len(data)}, beklenen={expected_size}"
                    )
                return data

        if ssl is None:
            if os.name == "nt":
                self.log(
                    "Python SSL kullanilamiyor; indirme Windows ag katmani ile yapiliyor.",
                    level="WARNING",
                )
                self._powershell_download_to_path(browser_download_url, self._headers(), file_path, timeout=60)
                if expected_size and os.path.getsize(file_path) != int(expected_size):
                    os.remove(file_path)
                    raise RuntimeError(f"Dosya boyutu uyumsuz (PowerShell): beklenen={expected_size}")
                self._verify_file_hash(file_path, asset_info)
                self.log(f"Indirme tamamlandi: {file_path}")
                return file_path
            if self._curl_available():
                self.log(
                    "Python SSL kullanilamiyor; indirme curl ile yapiliyor.",
                    level="WARNING",
                )
                self._curl_download_to_path(browser_download_url, file_path, timeout=60)
                if expected_size and os.path.getsize(file_path) != int(expected_size):
                    os.remove(file_path)
                    raise RuntimeError(f"Dosya boyutu uyumsuz (curl): beklenen={expected_size}")
                self._verify_file_hash(file_path, asset_info)
                self.log(f"Indirme tamamlandi: {file_path}")
                return file_path
            raise RuntimeError(self._format_request_error(RuntimeError("No module named '_ssl'")))

        try:
            data = _download_once()
        except (URLError, HTTPError) as e:
            if isinstance(e, HTTPError) and e.code == 401 and self._clear_invalid_public_token():
                try:
                    data = _download_once()
                except Exception as retry_error:
                    raise RuntimeError(f"Indirme basarisiz: {retry_error}") from retry_error
            elif isinstance(e, URLError) and self._is_ssl_verification_error(e):
                if os.name == "nt":
                    self.log(
                        "Python SSL dogrulamasi basarisiz oldu; indirme Windows ag katmani ile tekrar deneniyor.",
                        level="WARNING",
                    )
                    try:
                        self._powershell_download_to_path(browser_download_url, self._headers(), file_path, timeout=60)
                        if expected_size and os.path.getsize(file_path) != int(expected_size):
                            os.remove(file_path)
                            raise RuntimeError(f"Dosya boyutu uyumsuz (PowerShell fallback): beklenen={expected_size}")
                        self._verify_file_hash(file_path, asset_info)
                        self.log(f"Indirme tamamlandi: {file_path}")
                        return file_path
                    except Exception as fallback_error:
                        raise RuntimeError(
                            f"Indirme basarisiz: {self._format_request_error(e)} / PowerShell fallback: {fallback_error}"
                        ) from e
                elif self._curl_available():
                    self.log(
                        "Python SSL dogrulamasi basarisiz oldu; indirme curl ile tekrar deneniyor.",
                        level="WARNING",
                    )
                    try:
                        self._curl_download_to_path(browser_download_url, file_path, timeout=60)
                        if expected_size and os.path.getsize(file_path) != int(expected_size):
                            os.remove(file_path)
                            raise RuntimeError(f"Dosya boyutu uyumsuz (curl fallback): beklenen={expected_size}")
                        self._verify_file_hash(file_path, asset_info)
                        self.log(f"Indirme tamamlandi: {file_path}")
                        return file_path
                    except Exception as fallback_error:
                        raise RuntimeError(
                            f"Indirme basarisiz: {self._format_request_error(e)} / curl fallback: {fallback_error}"
                        ) from e
                else:
                    raise RuntimeError(f"Indirme basarisiz: {self._format_request_error(e)}") from e
            else:
                raise RuntimeError(f"Indirme basarisiz: {self._format_request_error(e)}") from e
        except Exception as e:
            raise RuntimeError(f"Indirme basarisiz: {e}") from e

        with open(file_path, "wb") as f:
            f.write(data)

        self._verify_file_hash(file_path, asset_info)
        self.log(f"Indirme tamamlandi: {file_path}")
        return file_path

    def _verify_file_hash(self, file_path, asset_info):
        if not os.path.isfile(file_path):
            return
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                sha256.update(chunk)
        computed = sha256.hexdigest()
        self.log(f"Dosya SHA256: {computed[:16]}...")
        expected = asset_info.get("expected_sha256")
        if expected and computed.lower() != expected.lower():
            try:
                os.remove(file_path)
            except OSError:
                pass
            raise RuntimeError(
                f"Hash uyusmazligi! Beklenen: {expected[:16]}..., Hesaplanan: {computed[:16]}..."
            )
        if not expected:
            self.log("Uyari: Release aciklamasinda SHA256 ozeti bulunamadi.", level="WARNING")
            if self.config.get("require_sha256", False):
                try:
                    os.remove(file_path)
                except OSError:
                    pass
                raise RuntimeError("Guvenlik: SHA256 dogrulama ozeti zorunlu ancak release icinde bulunamadi.")
        return computed

    def apply_update_from_zip(self, zip_path: str, target_dir: str):
        if not os.path.isfile(zip_path):
            raise RuntimeError(f"Zip dosyasi bulunamadi: {zip_path}")
        if not os.path.isdir(target_dir):
            raise RuntimeError(f"Hedef klasor bulunamadi: {target_dir}")

        self.log(f"Guncelleme uygulaniyor: {zip_path}")

        tmp_root = tempfile.mkdtemp(prefix="gas_flow_calc_update_")
        tmp_root_abs = os.path.abspath(tmp_root)

        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                total_size = 0
                for entry in zf.infolist():
                    if stat.S_ISLNK(entry.external_attr >> 16):
                        raise RuntimeError(
                            f"Guvenlik: Zip dosyasi symlink iceriyor. Reddedilen entry: {entry.filename}"
                        )
                    target_path = os.path.abspath(os.path.join(tmp_root, entry.filename))
                    if os.path.commonpath([tmp_root_abs, target_path]) != tmp_root_abs:
                        raise RuntimeError(
                            f"Guvenlik: Zip dosyasi path traversal iceriyor. Reddedilen entry: {entry.filename}"
                        )
                    total_size += max(0, entry.file_size)
                    if total_size > _MAX_ZIP_UNCOMPRESSED_BYTES:
                        raise RuntimeError("Guvenlik: Zip dosyasi maksimum izin verilen boyutu asiyor.")

                actual_total = 0
                for entry in zf.infolist():
                    target_path = os.path.abspath(os.path.join(tmp_root, entry.filename))
                    if entry.is_dir():
                        os.makedirs(target_path, exist_ok=True)
                        continue
                    os.makedirs(os.path.dirname(target_path), exist_ok=True)
                    with zf.open(entry, "r") as src, open(target_path, "wb") as dst:
                        while True:
                            chunk = src.read(65536)
                            if not chunk:
                                break
                            actual_total += len(chunk)
                            if actual_total > _MAX_ZIP_UNCOMPRESSED_BYTES:
                                raise RuntimeError("Guvenlik: Zip dosyasi maksimum izin verilen boyutu asiyor.")
                            dst.write(chunk)

            entries = os.listdir(tmp_root)
            extracted_root = tmp_root
            if len(entries) == 1 and os.path.isdir(os.path.join(tmp_root, entries[0])):
                extracted_root = os.path.join(tmp_root, entries[0])

            source_dir = extracted_root
            if self.app_subdir_in_zip:
                extracted_root_abs = os.path.abspath(extracted_root)
                candidate = os.path.abspath(os.path.join(extracted_root, self.app_subdir_in_zip))
                if os.path.commonpath([extracted_root_abs, candidate]) != extracted_root_abs:
                    raise RuntimeError(
                        f"Guvenlik: app_subdir_in_zip kok dizin disina cikiyor: {self.app_subdir_in_zip}"
                    )
                if os.path.isdir(candidate):
                    source_dir = candidate
                else:
                    self.log(f"Uyari: app_subdir_in_zip bulunamadi: {candidate}", level="WARNING")

            parent = os.path.dirname(target_dir.rstrip("/\\"))
            base = os.path.basename(target_dir.rstrip("/\\"))
            backup_dir = os.path.join(parent, f"{base}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            self.log(f"Yedek olusturuluyor: {backup_dir}")

            def ignore_patterns(_src, names):
                return {name for name in names if name in self.exclude_on_apply}

            shutil.copytree(target_dir, backup_dir, ignore=ignore_patterns)
            try:
                self._copy_over(source_dir, target_dir)
            except Exception as e:
                self.log(f"Guncelleme uygulanirken hata olustu, geri yukleme baslatiliyor: {e}", level="ERROR")
                try:
                    self._rollback_update(backup_dir, target_dir)
                    self.log("Geri yukleme tamamlandi.", level="INFO")
                except Exception as rollback_err:
                    self.log(f"Geri yukleme sirasinda kritik hata: {rollback_err}", level="CRITICAL")
                raise RuntimeError(f"Guncelleme uygulanamadi. Geri yukleme denendi. Hata: {e}") from e

            self.log("Guncelleme basariyla uygulandi. Uygulamayi yeniden baslatmaniz onerilir.")
            return {"backup_dir": backup_dir}
        finally:
            shutil.rmtree(tmp_root, ignore_errors=True)

    def _rollback_update(self, backup_dir: str, target_dir: str):
        if not os.path.isdir(backup_dir):
            return
        for item in os.listdir(target_dir):
            if item in self.exclude_on_apply:
                continue
            path = os.path.join(target_dir, item)
            try:
                if os.path.isdir(path) and not os.path.islink(path):
                    shutil.rmtree(path)
                else:
                    os.remove(path)
            except Exception as e:
                self.log(f"Geri yukleme temizligi sirasinda dosya silinemedi: {path}, Hata: {e}", level="WARNING")
        self._copy_over(backup_dir, target_dir)

    def _copy_over(self, src: str, dst: str):
        for root, dirs, files in os.walk(src):
            rel = os.path.relpath(root, src)
            target_root = os.path.join(dst, rel) if rel != os.curdir else dst
            os.makedirs(target_root, exist_ok=True)

            dirs[:] = [directory for directory in dirs if directory not in self.exclude_on_apply]

            for file_name in files:
                if file_name in self.exclude_on_apply:
                    continue
                source_path = os.path.join(root, file_name)
                target_path = os.path.join(target_root, file_name)
                os.makedirs(os.path.dirname(target_path), exist_ok=True)
                shutil.copy2(source_path, target_path)
