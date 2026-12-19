# RELEASE

## Release Checklist — v6.8.1

### Kapsam
- Cross-platform: Windows EXE + macOS DMG
- Code coverage: 77% (353 tests)
- Calculation engine, 3D/2D visualization, UI/theme, and updater security audit fixes
- Backward compatible config migration
- Python 3.13

### Versioning

- [x] `release_metadata.py`: `APP_VERSION = "6.8.1"` ✅
- [x] `version_info.txt`: `filevers=(6,8,1,0)`, `FileVersion=6.8.1` ✅
- [x] `CHANGELOG.md`: 6.8.1 başlığı eklendi ✅
- [x] `README.md`: versiyon güncellendi ✅
- [x] `app_paths.py`: `APP_DIR_NAME = "Gas Flow Calc"` + migration ✅

### Validation

- [x] `pytest -q` (353 passed)
- [x] `Sm3/h` ve `kg/s` eşdeğerlik testi (`tests/test_audit_fixes_calc.py`, `tests/test_e2e.py`, manuel smoke test)
- [x] 2D Şema & 3D Boru Hattı Görünümü tema, kamera ve metrik testleri (`tests/test_audit_fixes_ui_and_3d.py`, `tests/test_v681_ui_3d_services.py`)

### Packaging

- [x] `Gas Flow Calc V6.7 (Windows).spec` — PyInstaller (`ui.view_3d`, `ui.graphs`, `ui.schematic`, `pygerg`, `win32crypt` dahil)
- [x] `Gas Flow Calc V6.7 (macOS).spec` — PyInstaller (`ui.view_3d`, `ui.graphs`, `ui.schematic`, `pygerg` dahil)
- [x] CI workflow: `.github/workflows/build-exe.yml` (`MPLBACKEND=Agg`, `SHA256SUMS` dahil)

### Publishing

1. `git commit -m "chore(release): prepare v6.8.1"`
2. `git tag -a v6.8.1 -m "Gas Flow Calc v6.8.1"`
3. `git push origin master --tags`
4. CI çalışmasını bekle (Windows EXE + macOS DMG + source ZIP + SHA256SUMS)
5. Release sayfasında SHA-256 checksum'larını ve asset'leri doğrula
