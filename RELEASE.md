# RELEASE

## Release Checklist — v6.7.4

### Kapsam
- Cross-platform: Windows EXE + macOS DMG
- Code coverage: 76% (312 tests)
- Backward compatible config migration
- Python 3.13

### Versioning

- [x] `release_metadata.py`: `APP_VERSION = "6.7.4"` ✅
- [x] `version_info.txt`: `filevers=(6,7,4,0)`, `FileVersion=6.7.4` ✅
- [x] `CHANGELOG.md`: 6.7.4 başlığı eklendi ✅
- [x] `README.md`: versiyon güncellendi ✅
- [x] `app_paths.py`: `APP_DIR_NAME = "Gas Flow Calc"` + migration ✅

### Validation

- [x] `python3 -m pytest tests/ -q --tb=short` (312 test)
- [ ] `python3 main.py` (manuel başlatma)
- [ ] macOS local build: `pyinstaller "Gas Flow Calc V6.7 (macOS).spec" --clean`
- [ ] macOS DMG: `hdiutil create ... Gas_Flow_Calc_V6.7.4.dmg`
- [ ] Manuel senaryolar:
  - Sm³/h ve kg/s ile eşit fiziksel sonuçlar
  - Maksimum uzunlukta pozitif sonuç
  - Min çap seçimi + alternatifler
  - Tema geçişi (light/dark)
- [ ] Eski config migration: var olan `Gas Flow Calc V6.1\config.json` → yeni dizine taşınır

### Packaging

- [ ] `Gas Flow Calc V6.7 (Windows).spec` — PyInstaller
- [ ] `Gas Flow Calc V6.7 (macOS).spec` — PyInstaller
- [ ] CI workflow: `.github/workflows/build-exe.yml`
- [ ] Source ZIP: `git archive --format=zip ...`

### Publishing

1. `git add -A && git commit -m "chore(release): prepare v6.7.4"`
2. `git tag -a v6.7.4 -m "Gas Flow Calc v6.7.4"`
3. `git push origin master --tags`
4. CI çalışmasını bekle (Windows EXE + macOS DMG + source ZIP)
5. Release sayfasında SHA-256 checksum'larını doğrula
