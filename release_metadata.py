APP_NAME = "Gas Flow Calc"
APP_VERSION = "6.8.2"

RELEASE_NOTES = {
    "6.8.2": {
        "tr": """6.8.2 ile gelen duzeltmeler ve iyilestirmeler:

HESAP MOTORU, EOS & PERFORMANS:
- CoolProp cagrilarina COOLPROP_LOCK (RLock) thread guvenligi, _pressure_cache_key() alt-50 kPa cozunurluk ve PR fallback kopya korumasi eklendi.
- Gaz ivmelenme dongusu 8 sonumlu iterasyon + MIN_PRESSURE_PA siniriyla guncellendi; calculate_max_length() adaptif aralik belirleme (bracketing) ile hizlandirildi.
- AGA-8 calc_molar_mass() siralamasi / ierr kontrolu, DAK NR yakinsama kosulu ve detect_phase() icinde TR/EN uyumlu warning_code uretimi eklendi.

3D BORU HATTI GORUNUMU & 2D SEMA/GRAFIK:
- 3D gorunumde hatali OD_mm / sifir uzunluk / negatif vmin korumasi, iki faz gecis halkasi mesafe etiketi ve yandan gorunum ok uclari eklendi.
- 2D grafiklerde tek nokta isaretcisi ve 2D semada hata durumu, dinamik rozet genisligi ve grid renk tutarliligi saglandi.

ARAYUZ, RAPORLAMA, YERELLESTIRME & GUVENLIK:
- Bos/gecersiz sayisal girdilerde sessiz varsayilan atamasi kaldirildi; thick_val > 0 ve birim bazli alt sinir guncellemesi eklendi.
- JSON yüklemede NaN/Infinity reddi, atomik 0o600 oturum kaydi, CSV formul enjeksiyonu korumasi (_csv_safe_cell) ve tam TR/EN ceviriler saglandi.
- Auth Turkce buyuk harf / lockout_cycles sifirlama, platforma duyarli asset secimi, SHA256SUMS manifest dogrulamasi, mkdtemp indirme klasoru ve en dusuk yetkili CI publish-release isi eklendi.""",
        "en": """Fixes and improvements introduced in 6.8.2:

CALCULATION ENGINE, EOS & PERFORMANCE:
- Added COOLPROP_LOCK (RLock) thread safety around CoolProp calls, sub-50 kPa resolution in _pressure_cache_key(), and safe dict copies on PR fallbacks.
- Upgraded gas acceleration loop to 8 damped iterations near MIN_PRESSURE_PA and added adaptive root bracketing in calculate_max_length().
- Fixed AGA-8 calc_molar_mass() ordering / ierr checks, DAK NR convergence guard, and emitted localized warning_code across detect_phase().

3D PIPELINE VIEW & 2D SCHEMATIC/GRAPHS:
- Guarded 3D view against malformed OD_mm, zero-span axes, and negative vmin; added two-phase transition distance annotation and side-view arrow barbs.
- Added single-point chart markers, schematic error-state rendering, dynamic badge widths, and consistent grid colors.

UI, REPORTING, LOCALIZATION & SECURITY:
- Rejected blank/non-finite numeric inputs cleanly, enforced thick_val > 0, and synced unit-dependent entry bounds live.
- Added non-finite JSON rejection, atomic 0o600 session saves, CSV formula injection protection (_csv_safe_cell), and full TR/EN localization.
- Added Turkish uppercase password support, lockout cycle reset on login, platform-aware release asset selection, SHA256SUMS manifest lookup, mkdtemp download isolation, and least-privilege CI publish-release job.""",
    },
    "6.8.1": {
        "tr": """6.8.1 ile gelen duzeltmeler ve iyilestirmeler:

HESAP MOTORU, EOS & PERFORMANS:
- PR/SRK kubik cozucude denom_sq ve B<=1e-15 korumasi, Wichert-Aziz + DAK/AGA-8/GERG-88 guvenlik ve kalite kontrolleri eklendi.
- Iki asamali orta nokta (Heun) entegrasyonu, sikistirilabilir akista ivmelenme kaybi, kuresel vana Kv bazli dinamik K ve sinirli onbellekler eklendi.
- _phase_cache ve segment ici CoolProp yeniden kullanimiyla min-cap hesaplama suresi hizlandirildi.

3D BORU HATTI GORUNUMU & 2D SEMA/GRAFIK:
- 3D gorunumde >=20 segmente yeniden ornekleme, orta nokta renk haritasi (shade=False), iki faz gecis halkasi, olcege duyarli akis oku ve kamera acisi korumasi eklendi.
- 2D grafiker ve 3D panel icin tema uyumlu NavigationToolbar2Tk, temizleme yardimcilari ve 2D semada cakisma/debounce duzeltmeleri uygulandi.

ARAYUZ, TEMALAR, YERELLESTIRME & GUVENLIK:
- Koyu/yuksek kontrast temalarda ValidatedEntry gorunurlugu (TEntry/Error.TEntry), kaydirilabilir sol girdi paneli, ozel NPS, 0 Barg hedef basinci, stale thread korumasi ve tam TR/EN ceviriler eklendi.
- Ilk giriste zorunlu sifre degisimi, indirilen ZIP guncellemesi icin yonetici dogrulamasi, güvenli yonlendirme (Authorization header temizligi), akisli ZIP boyutu kontrolu ve CI SHA256SUMS eklendi.""",
        "en": """Fixes and improvements introduced in 6.8.1:

CALCULATION ENGINE, EOS & PERFORMANCE:
- Added cubic solver denom_sq and B<=1e-15 guards, Wichert-Aziz sour-gas correction, DAK/AGA-8/GERG-88 safety checks, and explicit shortcut annotations.
- Added 2-stage midpoint (Heun) integration, compressible gas acceleration term, dynamic ball-valve Kv calculation, bounded caches, and _phase_cache speedup.

3D PIPELINE VIEW & 2D SCHEMATIC/GRAPHS:
- Improved 3D pipeline view with >=20-segment resampling, midpoint facecolors (shade=False), two-phase transition ring, scale-invariant flow arrow, and camera angle preservation.
- Added themed NavigationToolbar2Tk, figure cleanup helpers, single-point markers in 2D charts, and 2D schematic debounce/badge overlap fixes.

UI, THEMES, LOCALIZATION & SECURITY:
- Fixed ValidatedEntry dark/contrast visibility via TEntry/Error.TEntry styles, added scrollable left input panel, manual/custom NPS option, 0 Barg target pressure support, stale thread run_id guard, and localized phase/velocity/alternative labels.
- Enforced password rotation on first login, admin auth for downloaded ZIP updates, cross-host redirect Authorization stripping, streaming ZIP bomb protection, and CI MPLBACKEND=Agg + SHA256SUMS uploads.""",
    },
    "6.8.0": {
        "tr": """6.8.0 ile gelen yenilikler ve duzeltmeler:

YENI 3D BORU HATTI GORUNUMU:
- Sonuc sekmelerine etkilesimli "3D Gorunum" sekmesi eklendi (matplotlib 3D).
- Boru hatti boyunca Basinc (bar) veya Hiz (m/s) renk skalasi, giris/cikis flanslari, akis yonu oku ve Izometrik/Yandan/Ustten kamera acilari desteklenir.

HESAP MOTORU & FIZIK DOGRULUGU:
- PR, SRK, Kay's Rule ve GERG-88 modellerinde Cp/Cv kutle kesri agirlikli ortak fonksiyona tasindi.
- PR/SRK uc reel kok durumunda Gibbs enerjisi (fugasite) tabanli faz koku secimi eklendi.
- Lockhart-Martinelli iki fazli basinc kaybi bolmesiz forma gecirilerek ciglenme noktasi yakinindaki hata giderildi.
- Nm3/h, MMSCFD ve bilinmeyen debi/basinc/sicaklik birimleri icin acik donusum ve hata korumasi eklendi.
- MIN_PRESSURE_PA sinirinda hayalet kayip birikimi durduruldu; min-cap hiz limiti 20-segment sonrasi dogrulanir.

ARAYUZ, 2D SEMA & SERVISLER:
- 2D semada Psig/Barg DeltaP % birim hatasi, min-cap cikis hizi gostergesi, kirpilma ve yuksek kontrast 3D boru golgelendirmesi duzeltildi.
- 2D grafiklerde bellek sizintisi giderildi ve yakinlastirma/kaydetme arac cubugu eklendi.
- Turkce ondalik virgul destegi, manuel OD/WT girisi kilidi, asenkron guncelleme kontrolu ve koyu/kontrast tema log/buton gorunurlugu duzeltildi.""",
        "en": """New features and fixes introduced in 6.8.0:

NEW 3D PIPELINE VIEW:
- Added an interactive "3D View" tab to results using Matplotlib 3D (zero extra dependencies).
- Renders a 3D cylindrical pipe mesh color-mapped by Pressure (bar) or Velocity (m/s) with inlet/outlet flanges, flow arrow, and Isometric/Side/Top camera presets.

CALCULATION ENGINE & PHYSICS:
- Fixed PR, SRK, Kay's Rule, and GERG-88 Cp/Cv to use mass-fraction weighting via a shared helper.
- Added Gibbs-energy/fugacity root selection for PR/SRK when three real roots exist.
- Switched Lockhart-Martinelli two-phase pressure drop to division-free form to prevent underestimation near dew point.
- Added explicit dispatch for Nm3/h, MMSCFD, and strict ValueError guards on unsupported units.
- Stopped phantom pressure-drop accumulation after MIN_PRESSURE_PA clamping and verified final 20-segment velocity limit in min-diameter sizing.

UI, 2D SCHEMATIC & SERVICES:
- Fixed 2D schematic Psig/Barg DeltaP % unit mismatch, min-diameter outlet velocity gauge, clipping, and high-contrast 3D pipe shading.
- Fixed Matplotlib Figure memory leak in 2D charts and added interactive NavigationToolbar2Tk.
- Fixed Turkish decimal-comma handling, manual OD/WT unlock, async update checks, dark/contrast theme log & button readability, and Advanced Mode reporting.""",
    },
    "6.7.4": {
        "tr": """6.7.4 ile gelen duzeltmeler ve iyilestirmeler:

HESAP MOTORU & FIZIK DOGRULUGU:
- SRK EOS kubik polinom katsayilari ve ideal gaz Cp/Cv (Mayer bagintisi) duzeltildi.
- GERG-88 yogunluk (kmol/m3 -> kg/m3) ve 0C/1 atm isil deger tablosu duzeltildi.
- Weymouth, Panhandle A/B empirik akis modelleri standart metrik formullerle yenilendi.
- lb/s & lb/h kutlesel debi donusumu, Gelismis Mod max-length L=0 kontrolu ve min-cap fallback duzeltildi.

GUVENLIK & GUNCELLEME:
- Ana indirme yolunda SHA-256 dogrulamasi, GitHub HTTPS URL allowlist, guvenli curl/PowerShell ve ZIP symlink/traversal korumasi eklendi.
- Varsayilan admin sifresi icin ilk giriste sifre degisimi, sabit zamanli giris ve fail-closed lockout eklendi.

ARAYUZ, CEVIRI & PERFORMANS:
- Birim donusumu sonrasi SI validasyon, kuresel vana Kv->K entegrasyonu ve TR/EN ceviri esitligi saglandi.
- CoolProp/termo onbellek optimizasyonu ile test ve hesaplama sureleri ~%40 hizlandirildi.""",
        "en": """Fixes and improvements introduced in 6.7.4:

CALCULATION ENGINE & PHYSICS:
- Fixed SRK EOS cubic polynomial coefficients and ideal-gas Cp/Cv via Mayer's relation.
- Fixed GERG-88 molar density units (kmol/m3 -> kg/m3) and 0C/1 atm calorific lookup table.
- Rewrote Weymouth, Panhandle A/B empirical models using standard metric formulations.
- Fixed lb/s & lb/h mass flow conversion, Advanced Mode max-length L=0 check, and min-diameter fallback.

SECURITY & UPDATER:
- Added SHA-256 verification on primary download path, GitHub HTTPS URL allowlist, hardened curl/PowerShell, and ZIP symlink/traversal guards.
- Enforced default password rotation on first login, constant-time login checks, and fail-closed lockout state.

UI, TRANSLATIONS & PERFORMANCE:
- Added post-conversion SI validation, ball valve Kv-to-K integration, and full TR/EN translation parity.
- Eliminated redundant CoolProp phase flashes and cached pure-component lookups (~40% faster suite).""",
    },
    "6.7.3": {
        "tr": """6.7.3 ile gelen yenilikler:

BIRLESIK MAKSIMUM-UZUNLUK COZUCU (Gelismis Mod):
- Maksimum uzunluk hedefinde compressible binary search, advanced mode aktifken segment bazli calculate_pressure_drop ile calisir.
- Legacy mode: mevcut bulk-avg cozucu aynen korunur.
- Iki cozucu arasinda <%%2 fark garantisi.""",
        "en": """New features introduced in 6.7.3:

UNIFIED MAX-LENGTH SOLVER (Advanced Mode):
- In max-length target, the compressible binary search now uses segment-level calculate_pressure_drop when advanced mode is on.
- Legacy mode: existing bulk-avg solver is preserved unchanged.
- <2% difference guarantee between the two solvers.""",
    },
    "6.7.2": {
        "tr": """6.7.2 ile gelen duzeltmeler ve yenilikler:

KOD KALITESI:
- main.py: Tekrarlanan add_row("Kutlesel Debi") kaldirildi (duplicate bug).
- flow/utils.py: Churchill surtunme faktorunde Re<2000 icin 64/Re laminer guard eklendi.
- flow/utils.py: LGE viskozite formulunde negatif yogunluk guard'i eklendi.

YENI OZELLIKLER (Gelismis Mod):
- Gorunum menusune "Gelismis Mod" toggle eklendi.
- Etkin: API RP 14E erozyon hiz limiti (malzemeye gore C faktoru).
- Etkin: Weymouth, Panhandle A, Panhandle B empirik model karsilastirmasi.
- Sonuclar tablosunda erozyon limidi ve empirik model farklari gosterilir.""",
        "en": """Fixes and features introduced in 6.7.2:

CODE QUALITY:
- main.py: Removed duplicate add_row("Kutlesel Debi") call (NameError bug).
- flow/utils.py: Added Re<2000 → f=64/Re laminar guard in Churchill friction factor.
- flow/utils.py: Added density floor guard in LGE viscosity formula.

NEW FEATURES (Advanced Mode):
- Added "Advanced Mode" toggle under View menu.
- When enabled: API RP 14E erosion velocity limit (material-based C factor).
- When enabled: Weymouth, Panhandle A, Panhandle B empirical model comparison.
- Erosion limit and empirical model differences shown in results table.""",
    },
    "6.7.1": {
        "tr": """6.7.1 ile gelen duzeltmeler:

SSL SERTIFIKA FALLBACK (macOS/Linux):
- Kurumsal ag SSL hatalarinda (CERTIFICATE_VERIFY_FAILED) guncelleme istekleri curl ile yeniden deneniyor.
- macOS ve Linux'ta PowerShell benzeri bir fallback saglanmis oldu.

PROFIL VERISI DUZELTILDI:
- Maksimum uzunluk hesaplamasinda fitting kayiplari nedeniyle erken donulen 4 farkli yolda profil verisi eksik kaliyordu.
- Minimum cap hesabinda standart boru bulunamadiginda da ayni sorun vardi.
- Artik tum erken donus yollari profil verisi iceriyor; grafikler ve profil tablosu bos kalmayacak.

GRAFIK SESSIZLIGI COZULDU:
- matplotlib eksik oldugunda veya profil verisi bulunamadiginda grafikler LogPanel'e uyari yaziyor.
- Kullanici artik grafiklerin neden cizilmedigini LogPanel'den gorebiliyor.
""",
        "en": """Fixes introduced in 6.7.1:

SSL CERTIFICATE FALLBACK (macOS/Linux):
- When corporate network SSL errors (CERTIFICATE_VERIFY_FAILED) occur, update requests are retried via curl.
- macOS and Linux now have a PowerShell-like SSL fallback mechanism.

PROFILE DATA FIXED:
- Four early-return paths in max-length calculation omitted profile_data when fitting losses exceeded the target.
- The min-diameter error path had the same issue.
- All early-return paths now include profile_data; charts and the profile table will no longer be empty.

CHART SILENCE RESOLVED:
- When matplotlib is missing or profile_data is unavailable, graphs now log a warning to the LogPanel.
- Users can now see why charts are not rendered.
""",
    },
    "6.7.0": {
        "tr": """6.7.0 ile gelen baslica yenilikler:

TEK KULLANICI GIRIS SISTEMI:
- Admin kullanici adi + sifre ile giris (varsayilan: admin / 123456)
- Login dialog pencere acilmadan once giris ister
- Admin panelden kullanici adi ve sifre degistirilebilir

GELISMIS BRUTE FORCE KORUMASI:
- Exponential backoff: 5 basarisiz deneme -> 30sn, sonra 60sn, 120sn, 240sn, 480sn, 24 saat
- Yapay 1 saniye gecikme: her basarisiz denemede otomatik yavaslatma
- HMAC imzali lockout state config'te persist edilir
- Kullanici adi enumeration engelleme (case-insensitive, constant-time karsilastirma)
- Maksimum 6 lockout cycle -> 24 saat kesin kilit

PLATFORM DESTEGI:
- macOS config yolu ~/Library/Application Support/Gas Flow Calc/ olarak duzeltildi
- Artik config .app paketi icine degil, dogru macOS konumuna yazilir

GERIYE UYUMLULUK:
- Eski config'te auth_admin_password_hash varsa auth_admin_username otomatik eklenir (admin)
- Eski lockout state'te "program" key'i varsa "login" e otomatik donusur
""",
        "en": """Highlights introduced in 6.7.0:

SINGLE USER LOGIN SYSTEM:
- Admin login with username + password (default: admin / 123456)
- Login dialog appears before the main window
- Admin can change username and password from the menu

ADVANCED BRUTE FORCE PROTECTION:
- Exponential backoff: 5 failed attempts -> 30s, then 60s, 120s, 240s, 480s, 24 hours
- Artificial 1-second delay on each failed login attempt
- HMAC-signed lockout state persisted in config.json
- Username enumeration prevention (case-insensitive, constant-time comparison)
- Maximum 6 lockout cycles -> 24-hour hard lock

PLATFORM SUPPORT:
- macOS config path fixed to ~/Library/Application Support/Gas Flow Calc/
- Config now written to the correct macOS location, not inside the .app bundle

BACKWARD COMPATIBILITY:
- Migrates existing auth_admin_password_hash by adding auth_admin_username = "admin"
- Migrates old "program" lockout key to "login" transparently
""",
    },
    "6.6.0": {
        "tr": """6.6.0 ile gelen baslica yenilikler:

CAPIK PLATFORM DESTEGI:
- Ilk resmi macOS surumu (DMG kalibi olarak dagitiliyor)
- macOS ve Windows icin ayri PyInstaller spec dosyalari
- GitHub Actions'da paralel Windows + macOS build

KALITE & TEST:
- Toplam 247 teste ulasildi (onceki: 173)
- Kod kapsamasi %65'e yukseltildi (onceki: %58)
- controllers.py: %96, reporting.py: %97
- Servis modulleri (progress, project_io, report_service) test kapsamina alindi

GERIYE UYUMLULUK:
- Uygulama veri dizini stabil hale getirildi ("Gas Flow Calc V6.1" -> "Gas Flow Calc")
- Eski dizinden config/token/session otomatik tasinir
- Eski proje JSON dosyalari sorunsuz acilir
- XOR sifrelenmis token'lar Fernet/DPAPI gecisinde okunmaya devam eder
- HMAC imzali lockout state geriye uyumlu calisir

GUNCELLEME AKISI:
- Release'lerde hem .exe (yeni kurulum) hem source ZIP (in-app guncelleme) sunulur
- config.json guncelleme sirasinda korunur
""",
        "en": """Highlights introduced in 6.6.0:

CROSS-PLATFORM SUPPORT:
- First official macOS release (distributed as DMG)
- Separate PyInstaller spec files for macOS and Windows
- Parallel Windows + macOS builds in GitHub Actions

QUALITY & TESTING:
- Expanded to 247 tests (previously 173)
- Code coverage increased to 65% (previously 58%)
- controllers.py: 96%, reporting.py: 97%
- Service-layer modules (progress, project_io, report_service) now tested

BACKWARD COMPATIBILITY:
- App data directory stabilized ("Gas Flow Calc V6.1" -> "Gas Flow Calc")
- Config/token/session auto-migrated from legacy directory
- Old project JSON files load without issues
- XOR-encrypted tokens still decodable after Fernet/DPAPI migration
- HMAC-signed lockout state remains backward compatible

UPDATE FLOW:
- Both .exe (fresh install) and source ZIP (in-app update) provided in releases
- config.json preserved during in-app updates
""",
    },
    "6.5.0": {
        "tr": """6.5.0 ile gelen baslica yenilikler:

MIMARI:
- calculations.py 1901 satirdan ~1017 satira bolundu (eos/, flow/, pipe/, thermo/ alt modulleri)
- main.py ~1148 satirdan ~870 satira bolundu (services/ modulleri)
- Renk paletleri theme_colors.py'de merkezilesti

KOD KALITESI:
- Tum sabit Turkce metinler t() cagrisina donusturuldu
- Yinelenen populate_results_table mantigi controllers.py'ye devredildi
- Dialog pencereleri _show_scrolled_dialog fabrikasinda birlestirildi

HESAP DOGRULUGU:
- fluids kutuphanesi ile Churchill surtunme faktoru capraz dogrulandi (< %2 sapma)
- thermo kutuphanesi ile MW, kritik ozellik ve yogunluk dogrulandi
- pygerg (GERG-88) ile sikistirilabilirlik dogrulandi

TEST:
- Toplam 173 teste ulasildi (+41 yeni test)
- state_manager (%26 → %69) ve ui/dialogs (%22 → %94) kapsamasi iyilestirildi
""",
        "en": """Highlights introduced in 6.5.0:

ARCHITECTURE:
- calculations.py split from 1901 to ~1017 lines (eos/, flow/, pipe/, thermo/ sub-modules)
- main.py split from ~1148 to ~870 lines (services/ modules)
- Color palettes centralized in theme_colors.py

CODE QUALITY:
- All hardcoded Turkish strings converted to t() translation calls
- Duplicate populate_results_table logic delegated to controllers.py
- Dialog windows consolidated via _show_scrolled_dialog factory

CALCULATION ACCURACY:
- Churchill friction factor cross-validated against fluids library (< 2% deviation)
- MW, critical properties, and density validated against thermo library
- Compressibility factor cross-validated against pygerg (GERG-88 standard)

TESTING:
- Expanded to 173 tests (+41 new)
- Coverage improved: state_manager (26% → 69%), ui/dialogs (22% → 94%)
""",
    },
    "6.4.0": {
        "tr": """6.4.0 ile gelen baslica yenilikler:

ARAYUZ & DENEYIM:
- Premium Dinamik Temalar: Tam entegre acik, koyu ve yuksek kontrastli renk paletleri ve modern mikro-animasyonlar eklendi.
- Gercek Zamanli Girdi Dogrulama (ValidatedEntry): Veri girerken anlik geri bildirim saglayan, ekrani kasmayan debounced girdi dogrulama altyapisi kuruldu.
- Dinamik Akis Semasi: Pencere boyutuna veya veri degisimine gore kendini anlik olarak yeniden cizen interaktif TK canvas akis semasi yeniden tasarlandi.
- Tercume Edilmis Matplotlib Grafikleri: Basinc kaybi, hiz ve faz profili grafikleri dil secimine (TR/EN) ve aktif temaya uyumlu hale getirildi.
- Otomatik Cap Secim Kilit Senkronizasyonu: Minimum Cap secildiginde boru geometri alanlari otomatik kilitlenir; hesaplama bittiginde secilen standart boru bilgileri bu alanlara otomatik doldurulur.

TEST ALTYAPISI:
- Toplam test sayisi 132'ye (+37 yeni test) cikarildi.
- Tema gecisleri, anlik girdi renk kontroleri, kilit mekanizmalari ve updater hata kurtarma (rollback) surecleri test kapsamına alindi.""",
        "en": """Highlights introduced in 6.4.0:

UI & UX:
- Premium Dynamic Themes: Fully integrated light, dark, and high contrast color themes with rich harmonized HSL palettes and micro-animations.
- Real-time Input Validation (ValidatedEntry): Real-time input checking with warning highlights and icons, powered by a non-blocking debounced design.
- Dynamic Flow Schematic: Completely rebuilt interactive TK canvas flow schematic that automatically redraws on panel resizing and inputs change.
- Translated Matplotlib Charts: Graphs (pressure drop, velocity, phase profiles) now dynamically translate labels, grids, and legend texts to match the active language and active theme styles.
- Minimum Diameter Selection Lock Sync: In Minimum Diameter mode, pipe geometry inputs are locked automatically; once calculations finish, the recommended pipe standard data is automatically populated into the locked fields.

TESTING INFRASTRUCTURE:
- Expanded regression and component test coverage to 132 tests (+37 new tests).
- Added test suites for dynamic theme persistence, real-time field validation colors, locked state UI behaviors, automatic input synchronization, and updater error rollbacks."""
    },
    "6.1.0": {
        "tr": """6.1.0 ile gelen baslica yenilikler:

- Uygulama tek dosya Windows .exe cikti ile dagitilacak sekilde duzenlendi.
- Ayar ve oturum dosyalari kullanici profilinde tutulmaya baslandi.
- GitHub uzerinden guncelleme altyapisi release tabanli calisacak sekilde hazirlandi.""",
        "en": """Highlights introduced in 6.1.0:

- The application was prepared for standalone Windows single-file .exe distribution.
- Configuration and session files were moved to the user profile directory.
- The GitHub update pipeline was prepared for release-based updates.""",
    },
    "6.1.1": {
        "tr": """6.1.1 ile gelen baslica yenilikler:

- Varsayilan guncelleme kaynagi GitHub Releases olacak sekilde guncellendi.
- Moduler UI dosyalari ve PyInstaller spec dosyasi repoya eklendi.
- Paketleme ayarlari tek dosya .exe uretimi icin iyilestirildi.""",
        "en": """Highlights introduced in 6.1.1:

- The default update source was switched to GitHub Releases.
- Modular UI files and the PyInstaller spec file were added to the repository.
- Packaging settings were improved for single-file .exe distribution.""",
    },
    "6.1.2": {
        "tr": """6.1.2 ile gelen baslica yenilikler:

- Yeni bir surum bulundugunda indirilecek dosyanin kayit konumu artik kullanici tarafindan seciliyor.
- Uygulama ici guncelleme akisinda .exe ve .zip dosyalari ayri sekilde ele aliniyor.
- Her surum icin release notlari merkezi bir metadata yapisinda tutuluyor.
- Surum numarasi tek noktadan yonetilecek sekilde duzenlendi.""",
        "en": """Highlights introduced in 6.1.2:

- When a new version is found, the user now chooses where the update file will be saved.
- The in-app update flow now handles .exe and .zip downloads separately.
- Release notes for each version are now stored in a centralized metadata structure.
- Version numbering was refactored to be managed from a single source of truth.""",
    },
    "6.1.3": {
        "tr": """6.1.3 ile gelen baslica yenilikler:

- Release derlemeleri artik program klasoru icindeki Releases klasorunde uretiliyor.
- Private GitHub repo kullanildiginda 404 hatasi daha acik bir mesaja donusturuldu.
- Private repo icin gerekirse GitHub token yerel ayarlara sorularak kaydedilebiliyor.""",
        "en": """Highlights introduced in 6.1.3:

- Release builds are now generated inside the Releases folder within the program directory.
- The 404 case for private GitHub repositories now produces a clearer message.
- For private repos, the app can now ask for a GitHub token and store it in local user settings.""",
    },
    "6.1.4": {
        "tr": """6.1.4 ile gelen baslica yenilikler:

- PyInstaller paketine eksik kalan unicodedata modulu acikca eklendi.
- Grafik modulu matplotlib bilesenlerini gec yukleyerek acilis kararliligi iyilestirildi.
- Uretilen .exe dosyasi artik surum numarasini adinda tasiyor.""",
        "en": """Highlights introduced in 6.1.4:

- The missing unicodedata module is now explicitly bundled in the PyInstaller package.
- The graph module now lazy-loads matplotlib components for more reliable startup behavior.
- Generated .exe files now include the version number in their file name.""",
    },
    "6.1.5": {
        "tr": """6.1.5 ile gelen baslica yenilikler:

- Varsayilan guncelleme kaynagi public GitHub repo olan SLedgehammer-dev12/gas-flow-calc olarak guncellendi.
- Eski private repo ayarlari olan yerel config dosyalari otomatik olarak yeni public repo ayarina tasiniyor.
- Guncelleme kontrolu artik token gerektirmeden GitHub release uzerinden calisiyor.""",
        "en": """Highlights introduced in 6.1.5:

- The default update source now points to the public GitHub repo SLedgehammer-dev12/gas-flow-calc.
- Existing local configs that still point to the older private repo are migrated automatically.
- Update checks now work through GitHub releases without requiring a token.""",
    },
    "6.1.6": {
        "tr": """6.1.6 ile gelen baslica yenilikler:

- CoolProp cagri katmani Python 3.13 ortami icin uyumlu hale getirildi ve expected bytes, str found hatasi giderildi.
- Gaz bilesimi anahtarlari artik hem ic ID hem CoolProp adi hem de gorunen etiketlerle guvenli sekilde esleniyor.
- Debi birimi yorumlamasi saglamlastirildi; Sm3/h etiket bozulmalarinda bile hesaplar artik kg/s ile karismiyor.
- CoolProp ve debi birimi icin regresyon testleri eklendi.""",
        "en": """Highlights introduced in 6.1.6:

- The CoolProp call layer was made compatible with Python 3.13, fixing the expected bytes, str found error.
- Gas composition keys are now resolved safely across internal IDs, CoolProp names, and display labels.
- Flow-unit parsing was hardened so Sm3/h label corruption no longer falls through as kg/s.
- Regression tests were added for CoolProp compatibility and flow-unit handling.""",
    },
    "6.1.7": {
        "tr": """6.1.7 ile gelen baslica yenilikler:

- Acilista varsayilan hesaplama hedefi ile aktif segmented buton gosterimi senkron hale getirildi.
- Proje yukleme ve ilk acilis akisi varsayilan hedef olarak Minimum Cap mantigi ile tutarli hale getirildi.
- GitHub guncelleyici icin SSL sertifika dogrulama hatalari daha acik mesajlanir hale getirildi.
- Windows ortaminda SSL zinciri Python tarafinda reddedilirse guncelleme istekleri PowerShell ag katmani ile yeniden deneniyor.""",
        "en": """Highlights introduced in 6.1.7:

- The startup default calculation target is now kept in sync with the active segmented-button state.
- Project loading and first-launch behavior now consistently default to Minimum Diameter.
- SSL certificate verification failures in the GitHub updater now produce clearer diagnostics.
- On Windows, update requests are retried through the PowerShell network stack when Python rejects the certificate chain.""",
    },
    "6.1.8": {
        "tr": """6.1.8 ile gelen baslica yenilikler:

- Program acilisina parola dogrulamasi eklendi; uygulama ancak dogru giris sifresi ile aciliyor.
- Admin rolu icin ayri parola yonetimi eklendi; admin hem kendi sifresini hem de program giris sifresini degistirebiliyor.
- Ilk kurulumda varsayilan admin sifresi ve program giris sifresi 123456 olarak baslatiliyor.
- Rapor olusturma yardimcilari ayrik bir module tasinarak ana pencere denetleyicisi sadelelestirildi.""",
        "en": """Highlights introduced in 6.1.8:

- Password verification was added to startup; the application now opens only after a valid access password is entered.
- A separate admin password-management flow was added; the admin can change both the admin password and the program access password.
- On first setup, both the default admin password and the default program access password start as 123456.
- Report formatting helpers were moved into a separate module to reduce controller complexity.""",
    },
    "6.1.9": {
        "tr": """6.1.9 ile gelen baslica yenilikler:

- Uygulama acilisinda otomatik GitHub release kontrolu yapiliyor ve yeni surum varsa indirme akisi teklif ediliyor.
- Hesaplama hedefi secimine gore sadece gerekli kullanici giris alanlari aktif kalacak sekilde arayuz davranisi duzenlendi.
- Maksimum uzunluk hesabinda standart hacimsel debi ile kutlesel debi yorumlamasi birlestirilerek 0.00 m gorunen hatali sonuclar giderildi.
- Hesap motoru ve UI davranislari icin yeni regresyon testleri eklendi.""",
        "en": """Highlights introduced in 6.1.9:

- The app now performs an automatic GitHub release check at startup and offers the download flow when a new version is available.
- The UI now enables only the user inputs required by the selected calculation target.
- Maximum-length calculations now normalize standard volumetric and mass-flow inputs consistently, fixing erroneous 0.00 m results.
- New regression tests were added for both calculation logic and UI behavior.""",
    },
    "6.1.10": {
        "tr": """6.1.10 ile gelen baslica yenilikler:

- Public GitHub repo kullanilirken yerelde sakli gecersiz token varsa updater artik bunu temizleyip kimliksiz olarak tekrar deniyor.
- Bu sayede eski private-repo gecisinden kalan tokenlar otomatik guncelleme akisini bozmaz hale getirildi.
- Public-repo token fallback davranisi icin regresyon testi eklendi.""",
        "en": """Highlights introduced in 6.1.10:

- When the app talks to a public GitHub repo and encounters a stale local token, the updater now clears it and retries anonymously.
- This prevents leftover tokens from older private-repo setups from breaking the automatic update flow.
- A regression test was added for the public-repo token fallback behavior.""",
    },
    "6.1.11": {
        "tr": """6.1.11 ile gelen baslica yenilikler:

- Arayuze yeni bir Gorunum menusu eklendi; acik, koyu ve yuksek kontrast tema secenekleri arasinda gecis yapilabiliyor.
- Secilen tema yerel ayarlara kaydediliyor ve uygulama yeniden acildiginda korunuyor.
- Gaz karisimi listesinin gorunen yuksekligi artirilarak ayni anda en az alti satirin izlenmesi kolaylastirildi.
- Proses kosullari bolumu daha kompakt bir grid duzeni ile yeniden yerlesitirildi; etiket, giris ve birim alanlari artik birbirinden fazla uzaklasmiyor.
- UI tarafina yeni regresyon testleri eklendi.""",
        "en": """Highlights introduced in 6.1.11:

- A new View menu was added with light, dark, and high-contrast theme options.
- The selected theme is now stored in local settings and restored on the next launch.
- The visible height of the gas-mixture list was increased so at least six rows can be viewed more comfortably.
- The process-conditions section was rearranged into a more compact grid so labels, inputs, and unit selectors stay visually closer together.
- Additional UI regression tests were added.""",
    },
    "6.1.12": {
        "tr": """6.1.12 ile gelen baslica yenilikler:

- Arayuz olay islemleri main.py'den ayrilarak yeni GasFlowController katmanina tasindi.
- Degisken okumalarindaki \"Â°C\" gibi encoding sorunlari giderildi.
- CoolProp exception yakalama kapsami daraltilarak sessiz termodinamik hatalarin onune gecildi.
- Sonik hiz hesaplamalarina ideal gaz fallback mantigi eklendi.
- Arka uca tum hesaplama operasyonlari (calculations.py) icin test kapsami eklendi.""",
        "en": """Highlights introduced in 6.1.12:

- UI event processing was decoupled from main.py and moved to a new GasFlowController layer.
- Unicode decoding issues like \"Â°C\" during variable reading were resolved.
- CoolProp exception catching was restricted to prevent silent thermodynamic calculation failures.
- Ideal gas fallback logic was added for sonic velocity calculations.
- Backend test coverage was expanded with new comprehensive test routines."""
    },
    "6.1.13": {
        "tr": """6.1.13 ile gelen baslica yenilikler:

- Minimum Cap hedef modunda uzunluk girisinin baslangicta gizli kalmasina neden olan UI mantik hatasi giderildi.
- Minimum Cap hedefi icin uretilen alternatif boru secenekleri ozet tablosuna artik gaz cikis hizlari da eklendi.""",
        "en": """Highlights introduced in 6.1.13:

- Fixed the UI logic bug that caused the length input to remain hidden at startup in Minimum Diameter mode.
- The summary table for alternative pipe options in the Minimum Diameter target now displays gas exit velocities."""
    },
    "6.2.0": {
        "tr": """6.2.0 ile gelen baslica yenilikler:

- Faz duyarlı akış motoru eklendi; segment bazında gaz, sivi ve iki faz bolgeleri izleniyor ve raporlanıyor.
- Sivi tek-faz hesabı Darcy-Weisbach tabanı uzerinde Churchill surtunme faktoru ve yogunluk degisimine bagli ivmelenme terimi ile iyilestirildi.
- Faz flash cozumunun zorlandigi kriyojenik ve metastabil noktalarda CoolProp envelope fallback mantigi eklendi; ham hata mesajlari yerine anlamli faz uyarlari uretiliyor.
- Detay rapora girilen kompozisyon ile giris/cikis PT noktalarindaki yogunluk, molekuler agirlik, Z, Cp, Cv, viskozite ve ses hizi gibi ozellikler eklendi.
- Akis tipi secimi Turkce/Ingilterce etiketlerden bagimsiz hale getirildi; guncelleyici ve paketleme zinciri SSL/runtime sorunlarina karsi sertlestirildi.""",
        "en": """Highlights introduced in 6.2.0:

- Added a phase-aware flow engine that tracks and reports gas, liquid, and two-phase regions segment by segment.
- Improved the single-phase liquid calculation with a Darcy-Weisbach base plus Churchill friction factor and a density-change acceleration term.
- Added CoolProp envelope fallbacks for cryogenic and metastable points so users get meaningful phase diagnostics instead of raw flash errors.
- Extended the detailed report with input composition plus inlet/outlet PT properties such as density, molecular weight, Z, Cp, Cv, viscosity, and speed of sound.
- Hardened flow-mode normalization across Turkish/English labels and improved updater/packaging resilience against SSL/runtime issues."""
    },
    "6.2.1": {
        "tr": """6.2.1 ile gelen baslica yenilikler:

- Kurumsal antivirüs (Windows Defender vb.) yazilimlarinin yanlis pozitif (false-positive) uyarilarini engellemek amaciyla paketleme ayarlarina exe versiyon ve yayinci bilgileri (metadata) eklendi.""",
        "en": """Highlights introduced in 6.2.1:

- Executable version and publisher metadata were added to the packaging build to prevent false-positive detections by corporate antivirus software (e.g., Windows Defender)."""
    },
    "6.3.0": {
        "tr": """6.3.0 ile gelen baslica yenilikler:

GUVENLIK:
- Admin sifre dogrulamasina brute-force korumasi eklendi (5 hatali deneme → 30 sn bekleme).
- GitHub token artik Windows DPAPI ile sifrelenerek saklaniyor, XOR gizlemesi kaldirildi.
- Indirilen guncelleme dosyalari SHA-256 hash karsilastirmasi ile dogrulaniyor.
- Release body icinde SHA256: <hash> formati destekleniyor.

PERFORMANS:
- Termodinamik cache akilli hale getirildi: gaz bilesimi degismedikce temizlenmiyor, cache hit orani artti.
- Uclu nokta sicakliklari (TTRIPLE) cache'lendi; faz tespiti sirasinda gereksiz CoolProp cagrilari azaltildi.
- Cache key hassasiyeti optimize edildi (100 Pa / 0.01 K).
- Colebrook iteratif surtunme faktoru Churchill explicit denklemi ile degistirildi.
- numpy bagimliligi tamamen kaldirildi; cubik EOS kok bulma Cardano kapali cozum ile yapiliyor (~300ms daha hizli acilis).
- DAK Newton-Raphson iterasyon sayisi 50→20, erken cikis eklendi.

MIMARI:
- GasFlowController (controllers.py) aktiflestirildi; start_calculation artik controller uzerinden veri topluyor.
- patch_main.py silindi; olü kod temizlendi.
- 10+ sessiz except Exception: pass blogu log'lu hale getirildi.
- Giris parola dogrulamasi geri eklendi (root.withdraw/deiconify yontemiyle).
- Min Cap alternatif secenekleri gosterme bug'i giderildi.

YENI TERMODINAMIK MODEL:
- AGA-8 GERG-2008 ve AGA-8 DETAIL modelleri eklendi (pyaga8 Rust kutuphanesi uzerinden).
- AGA-8, dogal gaz custody transfer standardidir; Z-faktoru ve yogunlukta en yuksek dogrulugu saglar.
- Viskozite Lee-Gonzalez-Eakin korelasyonu ile hesaplaniyor.
- CoolProp'tan 5-10x daha hizli termodinamik hesaplama.

KOD KALITESI:
- constants.py olusturuldu; fiziksel sabitler, birim donusumleri ve yakinsama degerleri tek noktadan yonetiliyor.
- Faz, formul ve uyari metinleri modul seviyesinde sabitlere cikarildi.
- Kullanilmayan functools.lru_cache import'u kaldirildi.

TEST:
- 95 test (onceki 37 test + 50 yeni + 8 PYAGA8): format_utils, app_paths, controllers, auth brute-force, edge case'ler, PYAGA8.
- pytest.ini, conftest.py eklendi; coverage altyapisi hazir.
- .gitignore test_*.py deseni sadece kok dizinle sinirlandirildi (tests/ dizini etkilenmez).

.opencode/:
- 4 agent (calc, ui, qa, release) ve 2 skill (analyze, verify) dosyasi olusturuldu; opencode ile uyumlu calisiyor.""",
        "en": """Highlights introduced in 6.3.0:

SECURITY:
- Brute-force protection added to admin password verification (5 failed attempts → 30 s lockout).
- GitHub token now encrypted via Windows DPAPI; XOR obfuscation removed.
- Downloaded update files are verified via SHA-256 hash comparison.
- Release body SHA256: <hash> format is now supported.

PERFORMANCE:
- Smart thermo cache: cleared only when gas composition changes, significantly improving cache hit ratio.
- Triple-point temperatures (TTRIPLE) are now cached, reducing redundant CoolProp calls during phase detection.
- Cache key precision optimized (100 Pa / 0.01 K).
- Iterative Colebrook friction factor replaced with explicit Churchill equation.
- numpy dependency completely removed; cubic EOS root-finding now uses a closed-form Cardano solver (~300ms faster startup).
- DAK Newton-Raphson iterations reduced 50→20 with early-exit.

ARCHITECTURE:
- GasFlowController (controllers.py) activated; start_calculation now collects data through the controller.
- patch_main.py deleted; dead code removed.
- 10+ silent except Exception: pass blocks are now properly logged.
- Application login restored (root.withdraw/deiconify method).
- Min Diameter alternatives display bug fixed.

NEW THERMODYNAMIC MODELS:
- AGA-8 GERG-2008 and AGA-8 DETAIL models added (via pyaga8 Rust library).
- AGA-8 is the industry standard for natural gas custody transfer; provides highest Z-factor and density accuracy.
- Viscosity computed via Lee-Gonzalez-Eakin correlation.
- 5-10x faster thermodynamic calculation than CoolProp.

CODE QUALITY:
- constants.py created; physical constants, unit conversions, and convergence values centrally managed.
- Phase, formula, and warning strings extracted to module-level constants.
- Unused functools.lru_cache import removed.

TESTING:
- 95 tests (previously 37 + 50 new + 8 PYAGA8): format_utils, app_paths, controllers, auth brute-force, edge cases, PYAGA8.
- pytest.ini, conftest.py added; coverage infrastructure ready.
- .gitignore test_*.py pattern now limited to root directory (tests/ unaffected).

.opencode/:
- 4 agents (calc, ui, qa, release) and 2 skills (analyze, verify) created; compatible with opencode."""
    }
}


def get_release_notes(version, language):
    notes = RELEASE_NOTES.get(version, {})
    return notes.get(language) or notes.get("en") or ""


def get_release_notes_title(version, language):
    if language == "tr":
        return f"Guncelleme Notlari (Versiyon {version})"
    return f"Update Notes (Version {version})"


def get_versioned_exe_stem(version=None):
    version = version or APP_VERSION
    return f"{APP_NAME} V{version}"


def get_versioned_exe_name(version=None):
    return f"{get_versioned_exe_stem(version)}.exe"
