# Changelog

## 6.8.2

### Calculation Engine, EOS & Performance
- **Thread Safety & Caching (`thermo/utils.py`, `calculations.py`)**: Added module-level `COOLPROP_LOCK` (`threading.RLock`), refined `_pressure_cache_key()` resolution below 50 kPa, copied CoolProp PR fallback dicts with two-phase `cpmass`/`cvmass`/`compressibility_factor` fallbacks, and strictly gated `precomputed_phase_code` reuse on matching cache keys.
- **Hydraulics, EOS & Root Search (`calculations.py`, `eos/models.py`, `pipe/selector.py`)**: Upgraded compressible acceleration to 8 damped iterations near `MIN_PRESSURE_PA`, added adaptive root bracketing in `calculate_max_length()`, fixed AGA-8 `calc_molar_mass()` ordering + `ierr` checks and DAK NR convergence criteria, emitted `warning_code` from `detect_phase()`, added `math.isfinite` pipe selector guards, and removed unused `normalize_fn`.

### 3D Pipeline View & 2D Schematic/Graphs
- **3D Pipeline View (`ui/view_3d.py`)**: Guarded malformed `OD_mm`, zero-span axial profiles, and negative `vmin`; added two-phase transition ring annotation, X-Z barbs on the flow arrow, explicit `master=container` on `metric_var`, and safe figure-first creation.
- **2D Graphs & Schematic (`ui/graphs.py`, `ui/schematic.py`)**: Added single-point chart markers and toolbar-first layout; skipped green `L_max` overlay on error results, added `winfo_exists()` guards, dynamic Q/velocity pill sizing, and consistent `grid_color` across themes.

### UI, Reporting, Localization & State
- **Validation, State & Panels (`ui/widgets.py`, `ui/panels/`, `controllers.py`, `state_manager.py`, `main.py`, `theme_manager.py`, `translations.py`)**: Rejected `NaN`/`Infinity`/overflow/non-integer `int` inputs, stopped silent default substitution on blank/invalid numeric fields, required `thick_val > 0`, guarded `None` `phase_info`/`erosion_velocity`/`empirical` in results table generation, updated `p_in`/`target_p` validation bounds on unit changes, fixed Factor E/T clipping and manual/ASME OD/WT locking, added non-finite JSON rejection, atomic `0o600` session persistence, canonical `"__custom__"` NPS serialization, and scoped left-panel scrolling.
- **Reporting & Progress (`reporting.py`, `services/report_service.py`, `services/progress.py`)**: Guarded `temperature_k=None`, localized `formula_mode`/`choked_code`/`length_clamped`, checked empty reports before opening save dialogs, added CSV formula-injection neutralization (`_csv_safe_cell`), and cancelled `_anim_after_id` on progress reset.

### Security, Updater, Packaging & CI
- **Auth & Paths (`auth.py`, `app_paths.py`)**: Supported Turkish uppercase characters (`any(ch.isupper() ...)`), reset `lockout_cycles` on successful auth, synced disk lockout state, rejected empty credentials before sleep, and expanded `_SENSITIVE_MIGRATION_KEYS` for install-dir config migration.
- **Updater & Service (`updater.py`, `services/update_service.py`)**: Added platform-aware release asset sorting (`.dmg`/`.exe`/`.zip`), `SHA256SUMS_*.txt` lookup (`require_sha256: True`), frozen `.zip` apply block, local `.zip` hash-mismatch deletion guard, cross-host `Authorization` header stripping on redirects, strict URL/repo validation (`\`, userinfo, port 443, `.`/`..`), `mkdtemp` (`0o700`) download isolation, per-install `.token_key` Fernet encryption, and plaintext `ghp_` token migration.
- **Packaging & CI (`.spec`, `pytest.ini`, `.github/workflows/build-exe.yml`)**: Updated macOS `.spec` to `exclude_binaries=True` + `COLLECT`, Windows SSL DLL globbing, `--cov-fail-under=75` in `pytest.ini`, and least-privilege `contents: read` build jobs with a dedicated `publish-release` job.

## 6.8.1

### Calculation Engine, EOS & Performance
- **EOS & Solver Hardening (`eos/solver.py`, `eos/models.py`, `calculations.py`)**: Guarded `denom_sq <= 0` in cubic solver, `B <= 1e-15` in fugacity calculation, deduplicated physical roots, added Wichert-Aziz sour-gas correction and damped NR/bisection in DAK, plus AGA-8 liquid retry and GERG-88 sanity guards.
- **Hydraulics & Dynamic $K$ (`flow/utils.py`, `calculations.py`)**: Split two-phase friction/fitting loss, added 2-stage midpoint (Heun) integration with compressible momentum acceleration term, dynamic `_resolve_total_k` for ball-valve $K_v$ across candidate pipe sizes, and `pressure_clamped`/`length_clamped` flags.
- **Caching & Performance (`calculations.py`)**: Added bounded caches (`_phase_cache`, `_phase_envelope_cache`, `_std_density_cache`, `_sorted_pipes_cache`), released `_cache_lock` around CoolProp calls, and reused in-segment thermodynamic properties + precomputed phase codes to eliminate redundant PT flashes.

### 3D Pipeline View & 2D Schematic/Graphs
- **3D Pipeline View (`ui/view_3d.py`)**: Added >=20-segment resampling, midpoint `facecolors` (`shade=False`), `set_box_aspect`, two-phase transition marker ring, scale-invariant flow arrow, preserved camera `(elev, azim)` angles, themed `NavigationToolbar2Tk`, and `clear_3d_pipeline`.
- **2D Graphs & Schematic (`ui/graphs.py`, `ui/schematic.py`)**: Added `clear_graphs`, single-point markers, themed toolbar, `<Configure>` debounce, adaptive flow formatting, non-overlapping fitting/velocity badges, and 2-row responsive detail bar wrapping.

### UI, Themes, Localization & Security
- **UI & State (`ui/widgets.py`, `theme_manager.py`, `translations.py`, `ui/panels/`, `controllers.py`, `state_manager.py`, `main.py`)**: Fixed `ValidatedEntry` Dark/Contrast legibility via `TEntry`/`Error.TEntry`, added scrollable left panel (`left_scroll_canvas`), manual/custom NPS option, `0 Barg` target pressure acceptance, stale calculation `_calc_run_id` guard, and localized phase/velocity/alternative/clamping labels.
- **Security, Updater & CI (`auth.py`, `services/`, `updater.py`, `.spec`, `.github/workflows/build-exe.yml`)**: Enforced password change on first login, admin password check before applying downloaded `.zip` updates, `_SafeRedirectHandler` stripping `Authorization` headers on cross-host redirects, streaming ZIP size enforcement, PyInstaller hidden imports, `MPLBACKEND=Agg`, and `SHA256SUMS` release uploads.

## 6.8.0

### New Features
- **Interactive 3D Pipeline View (`ui/view_3d.py`, `ui/panels/results_panel.py`)**: Added a dedicated `3D View` tab powered by Matplotlib 3D (`projection='3d'`) with no extra dependencies. Renders a 3D cylindrical pipe mesh color-mapped by Pressure (bar) or Velocity (m/s), inlet/outlet flanges, flow arrow, Isometric/Side/Top camera presets, interactive toolbar, and Light/Dark/High-Contrast theme support.

### Calculation Engine & Physics
- **Heat Capacity & EOS (`thermo/utils.py`, `eos/models.py`, `calculations.py`)**: Fixed PR, SRK, Kay's Rule, and GERG-88 `Cp`/`Cv` to weight mass-basis capacities by mass fraction instead of mole fraction; added Gibbs-energy/fugacity root selection in PR/SRK; added damped Newton-Raphson step in DAK; added `Hydrogen` + skipped-component warning in AGA-8; added C7/C8/H2S calorific values in GERG-88.
- **Two-Phase & Hydraulics (`flow/utils.py`, `calculations.py`)**: Replaced Lockhart-Martinelli clamping with division-free form (`dp_L + C*sqrt(dp_L*dp_V) + dp_V`) to prevent >10x underestimation near dew point; stopped phantom loss accumulation after `MIN_PRESSURE_PA` clamping; verified `velocity_out <= max_vel` after final 20-segment simulation in `calculate_min_diameter`; guarded `fast_calc` inner diameter monotonicity; added `specify_phase` in CoolProp two-phase split and retrograde supercritical envelope classification.
- **Units & Validation (`calculations.py`, `constants.py`)**: Added explicit unit dispatch (`Sm3/h`, `Sm³/h`, `Nm3/h`, `MMSCFD`, `kg/s`, `kg/h`, `lb/s`, `lb/h`) with `ValueError` on unknown units; wired `validate_inputs` into all calculation entry points; replaced `0.0` standard-density fallback with ideal-gas standard density.

### UI, 2D Schematic, Reporting & Services
- **2D Schematic & Graphs (`ui/schematic.py`, `ui/graphs.py`)**: Fixed `ΔP %` SI pressure conversion for `Psig`/`Barg`, aligned min-diameter gauge to `velocity_out`, fixed card clipping/overlap at 450px width, repaired 6-digit hex contrast shading, eliminated Matplotlib `Figure` memory leaks, and added `NavigationToolbar2Tk`.
- **UI, Locale & Themes (`main.py`, `controllers.py`, `state_manager.py`, `theme_manager.py`, `ui/`)**: Fixed Turkish decimal-comma handling across entries/gas panel/controllers, unlocked manual OD/WT fields (`normal` instead of `readonly`), added `Error.TEntry` style, fixed dark/contrast log & button readability, persisted canonical `comp_type`/`flow_type` across language switches, cleared stale results on load/edit, added Treeview scrollbars and gas-list mousewheel scrolling, and bounded log memory (`deque(maxlen=2000)`).
- **Reporting & Services (`reporting.py`, `services/`)**: Guarded min-diameter error dict (`KeyError` fix), added Advanced Mode sections to text reports, fixed empty CSV export + translated headers, and moved update checks/downloads onto background daemon threads.

## 6.7.4

### Calculation Engine & Physics
- **EOS (`eos/models.py`, `eos/solver.py`)**: Fixed SRK cubic polynomial coefficients, clamped `acos` domain near double roots, and replaced invalid `CV0MASS` calls with Mayer's relation (`Cp - R/MW`).
- **GERG-88 (`calculations.py`)**: Fixed 1000x density error (`pygerg.sgerg` returns `kmol/m³`), updated calorific lookup to ISO 6976 0°C/1 atm values with canonical key normalization, and enabled fallback warnings.
- **Empirical Models (`flow/utils.py`)**: Rewrote Weymouth, Panhandle A, and Panhandle B in standard metric form with `P_in <= P_out` guards, `MIN_PRESSURE_PA` floor, and aligned `EROSION_C_FACTORS` material keys.
- **Solvers & Units (`calculations.py`, `constants.py`, `pipe/selector.py`)**: Added `lb/s` & `lb/h` conversion, fixed `advanced_mode` max-length `L=0` check, guarded `ThreadPoolExecutor(max_workers=0)`, selected largest-ID min-diameter fallback with `weight_per_m`, made `convert_temperature_to_k` case-insensitive, and validated positive design inputs.

### Security & Updater Hardening
- **Updater (`updater.py`, `services/update_service.py`)**: Enforced SHA-256 verification on the primary `urlopen` download path, validated `repo`/`branch`/HTTPS GitHub URLs, prevented CLI token leakage in `curl` & PowerShell, hardened ZIP extraction (symlink rejection, Zip Slip, `app_subdir_in_zip`, 500 MB cap), and gated `open_config()` / `apply_update_from_file()` behind admin auth with cross-platform open support.
- **Auth & Config (`auth.py`, `app_paths.py`)**: Forced password change on default `admin`/`123456` credentials, eliminated login username timing side-channel, made lockout fail closed on tampered/unsigned HMAC, added Linux XDG path & POSIX `0o700`/`0o600` atomic `save_config()`, and stripped sensitive keys during install-dir migration.

### UI, Validation, Translations & Performance
- **Validation & State (`controllers.py`, `state_manager.py`, `main.py`, `ui/`)**: Validated pressure/temperature in SI after conversion, integrated `ball_valve_kv` into `total_k`, fixed raw-dict gas labels & `opt_weight`/`fast_calc` restoration, removed `TEntry` `TclError` bindings, preserved `flow_type` visibility binding, synced `is_calculating`, surfaced `phase_info` warnings, pruned 59 unused keys, and achieved 100% TR/EN translation parity.
- **Performance & Cleanup**: Eliminated redundant eager `detect_phase` calls, cached `get_pure_component_props`, removed unused `assets/` and legacy `config.json` dirs, and split dev/benchmark dependencies into `requirements-dev.txt`.

## 6.7.3

### Unified Max-Length Solver (Advanced Mode)
- **Max-length target**: When Advanced Mode is enabled, the compressible binary-search solver now uses segment-level `calculate_pressure_drop()` for each candidate length instead of bulk-average approximation.
- **Legacy mode**: Existing bulk-avg solver preserved unchanged.
- The two solvers produce results within <2% of each other on standard cases.

## 6.7.2

### Code Quality
- **main.py**: Removed duplicate `add_row("Kutlesel Debi", ...)` call that caused a `NameError` (the row was already added by `controllers.py`).
- **flow/utils.py**: Added `Re < 2000 → f = 64/Re` laminar guard in `churchill_friction_factor()` to prevent overflow when Reynolds number is near zero.
- **flow/utils.py**: Added density floor (`density_kg_m3 <= 0 → return 1e-6`) and Y exponent clamp in `lee_gonzalez_eakin_viscosity()`.

### New Features (Advanced Mode)
- **Advanced Mode toggle** added under the View menu (`menu_advanced_mode`).
- **API RP 14E erosion velocity limit**: Each pipe material has a `C` factor (122 for carbon steel, 180 for stainless); erosion limit = `C / sqrt(density)`. Shown in results when Advanced Mode is on.
- **Empirical model comparison**: Weymouth, Panhandle A, and Panhandle B flow equations are solved via binary-search pressure-drop solver and compared against Darcy-Weisbach + Churchill results. Shown in results when Advanced Mode is on.

### Translations
- Added TR/EN keys for `menu_advanced_mode`, `label_erosion_velocity`, `label_actual_velocity`, `label_empirical_comparison`.

## 6.7.1

### SSL Certificate Fallback (macOS/Linux)
- Corporate network SSL errors (`CERTIFICATE_VERIFY_FAILED`) now trigger a `curl` fallback on macOS and Linux, mirroring the existing PowerShell fallback on Windows.
- New `_curl_fetch_text()` and `_curl_download_to_path()` methods added to `updater.py`.

### Profile Data Fix
- **Max-length calculation**: All 4 early-return paths (equal pressure, phase-aware fitting loss, incompressible fitting loss, compressible fitting loss) now include `profile_data` in the result dict.
- **Min-diameter calculation**: The error path for "no matching pipe standard" now includes `profile_data`.
- Charts and profile table will no longer appear empty after these edge-case calculations.

### Chart Silence Resolved
- `ui/graphs.py` now calls `app.log_message()` when `matplotlib` is unavailable or when `profile_data` is missing/empty.
- Users can see the reason in the LogPanel instead of being left with an empty charts tab.

## 6.7.0

### Single User Login System
- **Admin login with username + password**: Default credentials `admin` / `123456`.
- **Login dialog** appears before the main window opens, replacing the old two-password system.
- **User settings menu**: Admin can change username and password from Help > User Settings.

### Advanced Brute Force Protection
- **Exponential backoff**: Lockout duration grows: 30s → 60s → 120s → 240s → 480s → 24h.
- **Artificial 1-second delay** on every failed login to slow automated brute force tools.
- **HMAC-signed lockout state** persisted across app restarts; tampering detected.
- **Username enumeration prevented**: Case-insensitive, constant-time username comparison.
- **Total lockout after 6 cycles**: 24-hour hard lock when maximum cycles reached.

### Platform Support
- **macOS config path fixed**: Now writes to `~/Library/Application Support/Gas Flow Calc/` instead of inside the `.app` bundle.

### Backward Compatibility
- Existing `auth_admin_password_hash` in config is preserved; `auth_admin_username = "admin"` is auto-added on first run.
- Old `"program"` lockout state key auto-migrates to `"login"`.

## 6.6.0

### Cross-Platform Support
- **First official macOS release**: Built with PyInstaller, packaged as DMG.
- **Separate PyInstaller specs**: `(Windows).spec` and `(macOS).spec` for platform-specific builds.
- **Dual CI pipeline**: GitHub Actions builds both Windows EXE and macOS DMG in parallel.

### Quality & Testing
- Test count expanded to **247 tests** (+74 from 6.5.0, +94 from 6.4.0).
- Code coverage increased to **65%** (was 58%).
- New test files: `test_coverage_phase1.py` (23 tests), `test_coverage_phase2.py` (17 tests), `test_services.py` (28 tests).
- Pure-logic modules brought to 100% coverage: `eos/solver`, `pipe/selector`, `theme_colors`, `flow/utils`, `flow_utils`, `target_utils`, `release_metadata`, `translations`, `services/project_io`, `services/report_service`, `ui/dialogs`.
- Service modules now tested: progress (98%), report_service (100%), project_io (100%).

### Backward Compatibility
- App data directory stabilized to `"Gas Flow Calc"` (no version number), with automatic one-time migration from legacy `"Gas Flow Calc V6.1"` directory.
- Token encryption fallback chain preserved (XOR → Fernet → DPAPI).
- HMAC lockout backward compatibility maintained.
- Old project JSON files load correctly via defensive `data.get()` patterns.

### Update Flow
- Release assets now include both standalone `.exe` and source `.zip` for in-app updates.
- `config.json` is preserved during zip-based updates via `exclude_on_apply`.

## 6.5.0

### Architecture
- **calculations.py split**: Extracted EOS solver, friction factor, viscosity, phase detection, pipe selection, and thermo helpers into dedicated modules (`eos/`, `flow/`, `pipe/`, `thermo/`, `phase/`). Reduced from 1901 to ~1017 lines.
- **main.py split**: Extracted progress rendering, update checking, report generation, and project I/O into `services/` modules. Reduced from ~1148 to ~870 lines.
- **Theme color centralization**: Created `theme_colors.py` as the single color palette source, eliminating scattered color references in graphs, schematic, and widgets.

### Code Quality
- **Hardcoded Turkish strings removed**: All validation messages, result labels, dialog titles, and log messages now use `t()` calls backed by translation dictionaries (controllers.py, reporting.py, gas_panel.py, main.py).
- **Duplicate logic merged**: `main.py:populate_results_table` now delegates to `controllers.py:get_results_table_data`, eliminating duplicate label/formatting logic.
- **Dialog deduplication**: `show_user_guide` and `show_program_details` refactored into `_show_scrolled_dialog` factory.

### Calculation Accuracy
- **fluids library cross-validation**: Added tests comparing Churchill friction factor against `fluids.friction_factor` (max 2% deviation across 56 Re/roughness combos).
- **thermo library cross-check**: Added MW, critical property, and density validation against the `thermo` Chemical database.
- **GERG-88/SGERG validation**: Added compressibility factor cross-validation against `pygerg` (GERG-88 standard) for typical natural gas compositions at various pressures.

### Testing & Infrastructure
- Test coverage expanded to **173 tests** (+41 new).
- Added tests for `state_manager.py` (26% → 69% coverage) and `ui/dialogs.py` (22% → 94% coverage).
- `.coveragerc` isolates coverage measurement (excludes test files).

## 6.4.0

### UI & UX
- **Premium Dynamic Themes**: Refactored the UI styling engine to offer fully integrated Light, Dark, and High Contrast themes with premium cohesive HSL color palettes and micro-animations.
- **Debounced Input Validation (`ValidatedEntry`)**: Implemented active input verification that provides real-time visual feedback (warning icons, border highlights) using a non-blocking debouncing algorithm to guarantee input correctness.
- **Dynamic Schematic Canvas**: Rebuilt the interactive flow schematic using TK canvas rendering that dynamically redraws on panel resizing and state changes.
- **Translated Matplotlib Visualizations**: Charts (Pressure Drop profile, Velocity profile, Phase profiles) now dynamically translate all labels, grids, and legend text when the language switches, styling chart palettes to match the current theme.
- **Minimum Diameter Selection Automation**: In Minimum Diameter target mode, pipe geometry inputs (NPS, Schedule, manual diameter, wall thickness) are automatically locked. Once calculations complete, the app automatically writes the recommended standard pipe information into these fields, improving synchronization.

### Testing & Infrastructure
- Expanded regression and component test coverage to **132 tests** (+37 new tests).
- Added test suites for dynamic theme persistence, real-time field validation colors, locked state UI behaviors, automatic input synchronization, and updater error rollbacks.

## 6.3.0

### Security
- Added brute-force protection to admin password verification (5 failed attempts → 30 s lockout).
- GitHub token now encrypted via Windows DPAPI; XOR obfuscation removed.
- Downloaded update files are verified via SHA-256 hash comparison.
- Release body SHA256: <hash> format is now supported.

### Performance
- Smart thermo cache: cleared only when gas composition changes, significantly improving cache hit ratio.
- Triple-point temperatures (TTRIPLE) are now cached, reducing redundant CoolProp calls during phase detection.
- Cache key precision optimized (100 Pa / 0.01 K).
- Iterative Colebrook friction factor replaced with explicit Churchill equation.
- numpy dependency completely removed; cubic EOS root-finding now uses a closed-form Cardano solver (~300ms faster startup).
- DAK Newton-Raphson iterations reduced 50→20 with early-exit.

### Architecture
- GasFlowController (controllers.py) activated; start_calculation now collects data through the controller.
- patch_main.py deleted; dead code removed.
- 10+ silent except Exception: pass blocks are now properly logged.
- Application login restored (root.withdraw/deiconify method).
- Min Diameter alternatives display bug fixed.

### Thermodynamics
- AGA-8 GERG-2008 and AGA-8 DETAIL models added (via pyaga8 Rust library).
- Viscosity computed via Lee-Gonzalez-Eakin correlation.
- 5-10x faster thermodynamic calculation than CoolProp.

### Testing & Ecosystem
- 95 tests (previously 37 + 50 new + 8 PYAGA8): format_utils, app_paths, controllers, auth brute-force, edge cases, PYAGA8.
- pytest.ini, conftest.py added; coverage infrastructure ready.
- .gitignore test_*.py pattern now limited to root directory (tests/ unaffected).
- 4 agents (calc, ui, qa, release) and 2 skills (analyze, verify) created; compatible with opencode.

## 6.2.1

- Executable version and publisher metadata were added to the packaging build to prevent false-positive detections by corporate antivirus software (e.g., Windows Defender).

## 6.2.0

- Added a phase-aware flow engine that tracks gas, liquid, and two-phase conditions along the pipe profile.
- Improved single-phase liquid calculations with Churchill friction-factor handling and a density-change acceleration term.
- Hardened CoolProp phase/property handling for cryogenic and metastable points using envelope-based fallbacks and safer formatting paths.
- Expanded detailed reports to include input composition and inlet/outlet thermophysical properties.
- Normalized flow-mode handling across Turkish and English labels and carried the phase-aware logic into max-length and minimum-diameter workflows.

## 6.1.13

- Fixed Length input visibility bug in Minimum Diameter mode that kept the field hidden on startup.
- Enhanced summary table for Minimum Diameter calculations to display Gas Velocity for alternative pipe options.

## 6.1.12

- Removed hardcoded UI layer manipulation from `main.py` and introduced `GasFlowController` for state processing.
- Resolved Unicode decoding artifacts ("Â°C") due to Latin-1 fallback string reading in Tkinter string vars.
- Restricted `Exception` catching in CoolProp properties to `ValueError` limiting silent thermodynamic calculation failures.
- Implemented Ideal Gas sonic velocity fallbacks for hydrogen-rich mixtures failing state equations.
- Removed duplicated derivative structures in `calculations.py` pseudo-critical function.
- Expanded backend module test suite providing unit tests for all GasFlowCalculator algorithms.

## 6.1.11

- Added a new View menu with light, dark, and high-contrast themes.
- Persisted the selected UI theme in local config so it is restored on the next launch.
- Increased the visible height of the gas-mixture list so at least six rows are comfortably visible.
- Tightened the process-conditions layout so labels, inputs, and unit selectors stay closer together on resize.
- Added UI regression coverage for theme switching and the taller gas-mixture list.

## 6.1.10

- Fixed the updater for public GitHub repos so an invalid stored token is cleared and the request is retried anonymously.
- Prevented stale tokens from older private-repo setups from blocking automatic update checks and asset downloads.
- Added regression coverage for the public-repo token fallback path.

## 6.1.9

- Added an automatic startup update check that offers the GitHub release download flow when a newer version is available.
- Enabled and disabled user input fields dynamically so each calculation target only leaves the required inputs active.
- Fixed maximum-length calculations so standard volumetric flow is normalized consistently and no longer collapses into incorrect `0.00 m` results.
- Added regression coverage for the updated max-length logic, startup update prompt, and target-based UI state handling.

## 6.1.8

- Added a startup password gate so the program opens only after a valid access password is entered.
- Added admin-only password management for both the admin password and the program access password.
- Set the initial default admin password and program access password to `123456`.
- Moved text-report formatting into a dedicated helper module to continue reducing `main.py` responsibility.

## 6.1.7

- Fixed the startup calculation-target mismatch so the active segmented button matches the default `Minimum Diameter` mode.
- Aligned project-load fallback behavior with the same `Minimum Diameter` default target.
- Clarified GitHub updater SSL certificate verification errors for corporate/intercepted network environments.
- Added a Windows PowerShell network-stack fallback for updater requests when Python rejects the TLS certificate chain.

## 6.1.6

- Fixed the Python 3.13 `CoolProp` string/bytes compatibility failure that caused `expected bytes, str found`.
- Normalized gas-name handling across internal IDs, CoolProp names, and display labels.
- Hardened flow-unit parsing so corrupted `Sm3/h` labels no longer get treated as `kg/s`.
- Added regression coverage for the updated CoolProp and unit-handling paths.

## 6.1.5

- Switched the updater default repo to the public `SLedgehammer-dev12/gas-flow-calc` repository.
- Added automatic migration for legacy local configs that still reference the older private repo.
- Removed the default private-repo update requirement so release checks can work without a token.

## 6.1.4

- Explicitly bundled `unicodedata` for PyInstaller builds to prevent packaged startup crashes.
- Lazy-loaded matplotlib Tk backend imports in the graph module.
- Switched the packaged executable name to a versioned format such as `Gas Flow Calc V6.1.4.exe`.

## 6.1.3

- Added a dedicated `Releases` folder for local packaged `.exe` outputs.
- Improved the private GitHub repo 404 message so the cause is clearer.
- Clarified the local-token-based update path for private repository usage.

## 6.1.2

- Added a save-location prompt before downloading update files.
- Split the update flow for `.exe` and `.zip` packages.
- Centralized version metadata and local release notes.
- Moved the default GitHub update source to `SLedgehammer-dev12/gas-flow-calc-v6-1`.

## 6.1.1

- Switched the updater defaults to GitHub Releases.
- Added modular UI source files and the PyInstaller spec file to the repository.
- Improved single-file `.exe` packaging.

## 6.1.0

- Prepared the app for standalone Windows `.exe` distribution.
- Moved config and session storage into the user profile.
- Added the first release-based update preparation work.
