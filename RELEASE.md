# RELEASE

## Release Checklist — v6.8.2

### Kapsam
- Cross-platform: Windows EXE + macOS DMG
- Code coverage: 76.29% (373 tests, `--cov-fail-under=75`)
- Deep audit fixes across calculation engine, 3D/2D visualization, UI/reporting/localization, auth/updater security, packaging, and CI
- Backward compatible config migration
- Python 3.13

### Versioning

- [x] `release_metadata.py`: `APP_VERSION = "6.8.2"` ✅
- [x] `version_info.txt`: `filevers=(6,8,2,0)`, `FileVersion=6.8.2` ✅
- [x] `CHANGELOG.md`: 6.8.2 başlığı eklendi ✅
- [x] `README.md`: versiyon güncellendi ✅
- [x] `app_paths.py`: `APP_DIR_NAME = "Gas Flow Calc"` + `_SENSITIVE_MIGRATION_KEYS` + `_MIGRATED_DIRS` ✅

### Validation

- [x] `pytest -q` (373 passed, 76.29% coverage)
- [x] `Sm3/h` ve `kg/s` eşdeğerlik testi (`tests/test_audit_fixes_calc.py`, `tests/test_e2e.py`, manuel smoke test)
- [x] Hesap motoru, 2D Şema, 3D Görünüm, UI, güvenlik & güncelleyici regresyon testleri (`tests/test_v682_calc_fixes.py`, `tests/test_v682_security_ui_fixes.py`)

### Packaging

- [x] `Gas Flow Calc V6.7 (Windows).spec` — PyInstaller (`libssl-3*.dll` / `libcrypto-3*.dll` glob dahil)
- [x] `Gas Flow Calc V6.7 (macOS).spec` — PyInstaller (`exclude_binaries=True` + `COLLECT` inside `BUNDLE`)
- [x] CI workflow: `.github/workflows/build-exe.yml` (`contents: read` build jobs + `publish-release` job, PR/push test gating, `SHA256SUMS`)

### Publishing

1. `git commit -m "chore(release): prepare v6.8.2"`
2. `git tag -a v6.8.2 -m "Gas Flow Calc v6.8.2"`
3. `git push origin master --tags`
4. CI çalışmasını bekle (Windows EXE + macOS DMG + source ZIP + SHA256SUMS)
5. Release sayfasında SHA-256 checksum'larını ve asset'leri doğrula
