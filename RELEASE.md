# RELEASE

## Release Checklist — v6.8.0

### Kapsam
- Cross-platform: Windows EXE + macOS DMG
- Code coverage: 77% (332 tests)
- Interactive 3D Pipeline View (`ui/view_3d.py`) + 2D Schematic/Graphs fixes
- Backward compatible config migration
- Python 3.13

### Versioning

- [x] `release_metadata.py`: `APP_VERSION = "6.8.0"` ✅
- [x] `version_info.txt`: `filevers=(6,8,0,0)`, `FileVersion=6.8.0` ✅
- [x] `CHANGELOG.md`: 6.8.0 başlığı eklendi ✅
- [x] `README.md`: versiyon güncellendi ✅
- [x] `app_paths.py`: `APP_DIR_NAME = "Gas Flow Calc"` + migration ✅

### Validation

- [x] `python3 -m pytest tests/ -q --tb=short` (332 test)
- [x] `Sm3/h` ve `kg/s` eşdeğerlik testi (`tests/test_audit_fixes_calc.py`, `tests/test_e2e.py`)
- [x] 2D Şema & 3D Boru Hattı Görünümü tema ve metrik testleri (`tests/test_audit_fixes_ui_and_3d.py`)

### Packaging

- [x] `Gas Flow Calc V6.7 (Windows).spec` — PyInstaller (`ui.view_3d` + `mpl_toolkits.mplot3d` dahil)
- [x] `Gas Flow Calc V6.7 (macOS).spec` — PyInstaller (`ui.view_3d` + `mpl_toolkits.mplot3d` dahil)
- [x] CI workflow: `.github/workflows/build-exe.yml`

### Publishing

1. `git commit -m "chore(release): prepare v6.8.0"`
2. `git tag -a v6.8.0 -m "Gas Flow Calc v6.8.0"`
3. `git push origin master --tags`
4. CI çalışmasını bekle (Windows EXE + macOS DMG + source ZIP)
5. Release sayfasında SHA-256 checksum'larını doğrula
