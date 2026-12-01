# Task Checklist: Deep Audit Fixes & Hardening

---

## Phase 1: Calculation Engine & Physics Fixes

### Task 1.1: EOS & Empirical Flow Models Physics Fixes
**Description:** Fix SRK cubic polynomial coefficients, `solve_cubic` `acos` domain boundary, `CV0MASS` ideal-gas `Cv` calculation, Weymouth/Panhandle A/B metric formulas & 1000x density error, `compute_empirical_pressure_drop` `P_low` floor, and `EROSION_C_FACTORS` material keys.
**Acceptance criteria:**
- [x] `eos/models.py` uses SRK cubic coefficients `(a2=-1, a1=A-B-B^2, a0=-AB)` when `EOS_type != "PR"` and Mayer's relation `cv_i = cp_i - R/MW`
- [x] `eos/solver.py` clamps `math.acos` argument to `[-1.0, 1.0]`
- [x] `flow/utils.py` Weymouth, Panhandle A, and Panhandle B produce physically accurate mass flows, efficiency monotonicity, `P_in <= P_out -> 0.0` guard, `MIN_PRESSURE_PA` floor, and aligned `EROSION_C_FACTORS` keys
**Verification:**
- [x] Tests pass: `pytest -q tests/test_eos_solver.py tests/test_pyaga8.py tests/test_calculations.py tests/test_accuracy_benchmarks.py` (41 passed)
**Dependencies:** None
**Files likely touched:** `eos/models.py`, `eos/solver.py`, `flow/utils.py`, `tests/test_eos_solver.py`, `tests/test_pyaga8.py`, `tests/test_calculations.py`
**Estimated scope:** Medium (3-6 files)

### Task 1.2: Flow Units, GERG-88, Max-Length, Min-Diameter & Constants Fixes
**Description:** Fix `lb/s` and `lb/h` conversion, PR fallback `standard_density` overwrite guard, `calculate_pseudo_critical_properties` `CV0MASS` fallback, `calculate_aga8_properties` `viscosity_fallback` flag, `calculate_gerg88_properties` HHV keys + `kmol/m³` density + fallback logging, `calculate_max_length` `advanced_mode` `L=0` copy, `calculate_min_diameter` `ThreadPoolExecutor(max_workers=0)` guard + largest-ID fallback, case-insensitive `convert_temperature_to_k`, and `pipe/selector.py` positive parameter validation.
**Acceptance criteria:**
- [x] `calculate_mass_flow_rate` converts `lb/s` and `lb/h` via `0.45359237`
- [x] `calculate_gerg88_properties` uses 0°C/1 atm HHV table with normalized keys, `kmol/m³` density (`molar_density_kmol * MW_mix`), Mayer `Cv`, and proper `thermo_fallback`/`viscosity_fallback` flags
- [x] `calculate_max_length(advanced_mode=True)` sets `L=0.0` for zero-length check; `calculate_min_diameter` handles empty `alt_inputs` and selects largest-ID fallback with `weight_per_m`
- [x] `convert_temperature_to_k` handles `"c"`, `"f"`, `"k"`; `get_sorted_pipes` raises `ValueError` for non-positive `SMYS_mpa`/`F`/`E`/`T`
**Verification:**
- [x] Tests pass: `pytest -q tests/test_unit_conversions.py tests/test_calculations.py tests/test_pyaga8.py` (30+ passed)
**Dependencies:** Task 1.1
**Files likely touched:** `calculations.py`, `constants.py`, `pipe/selector.py`, `tests/test_unit_conversions.py`, `tests/test_calculations.py`
**Estimated scope:** Medium (5 files)

### Checkpoint 1: Phase 1 Complete
- [x] `pytest -q` passes completely (276 passed, 0 failures, 0 errors)
- [x] All Phase 1 acceptance criteria verified

---

## Phase 2: Security & Updater Hardening

### Task 2.1: Updater Integrity, URL/CLI & ZIP Extraction Hardening
**Description:** Enforce SHA-256 verification on normal `urlopen` download path (fail closed in releases mode, delete tampered file on mismatch), validate `repo`/`branch`/HTTPS GitHub URLs, sanitize `curl` stdin config and PowerShell env token passing, harden ZIP extraction against symlinks/Zip Slip/ZIP bombs, and add cross-platform + admin-authenticated `open_config`/`apply_update_from_file`.
**Acceptance criteria:**
- [x] `urlopen` path calls `_verify_file_hash` and deletes file on mismatch
- [x] URL allowlist + `curl` `--fail --proto =https --tlsv1.2 --` + no CLI token leakage
- [x] ZIP extraction uses `mkdtemp`, rejects symlinks, validates `app_subdir_in_zip`, caps uncompressed size
- [x] `UpdateService.open_config()` works on macOS/Linux/Windows behind admin password prompt
**Verification:**
- [x] Tests pass: `pytest -q tests/test_updater_ssl.py tests/test_updater_rollback.py tests/test_updater_public_token_fallback.py tests/test_services.py` (40 passed)
**Dependencies:** Checkpoint 1
**Files likely touched:** `updater.py`, `services/update_service.py`, `tests/test_updater_ssl.py`, `tests/test_updater_rollback.py`, `tests/test_services.py`
**Estimated scope:** Medium (5 files)

### Task 2.2: Auth, Lockout, Token Storage & Config Permissions Hardening
**Description:** Force password rotation on default `admin`/`123456` credentials, eliminate login username-enumeration timing side-channel, fail closed on tampered/unsigned lockout HMAC, set `0o700`/`0o600` POSIX permissions and XDG Linux config path, avoid migrating auth/token keys from install dir, add `cryptography` to `requirements.txt`, and isolate `tests/test_auth_lockout.py` from real user `config.json` + test real `LoginDialog._do_login()`.
**Acceptance criteria:**
- [x] Default credentials trigger forced password rotation before main app access
- [x] `LoginDialog._do_login()` always verifies both username and password in constant time
- [x] Lockout rejects unsigned/tampered state instead of resetting to 0
- [x] Auth tests never mutate real `config.json` on disk
**Verification:**
- [x] Tests pass: `pytest -q tests/test_auth.py tests/test_auth_lockout.py tests/test_app_paths.py` (41 passed)
**Dependencies:** Task 2.1
**Files likely touched:** `auth.py`, `app_paths.py`, `requirements.txt`, `tests/test_auth.py`, `tests/test_auth_lockout.py`, `tests/test_app_paths.py`
**Estimated scope:** Medium (5-6 files)

### Checkpoint 2: Phase 2 Complete
- [x] Security regression tests & full `pytest -q` pass (289 passed)

---

## Phase 3: UI, State Management, Validation & Translations

### Task 3.1: Post-Conversion Validation, `ball_valve_kv` Integration & `StateManager` Fixes
**Description:** Validate pressure and temperature in SI units (`Pa`, `K`) after unit conversion in `controllers.py`, use language-independent checks for `comp_type` and `velocity_status`, integrate `ball_valve_kv` into `total_k`, fix `StateManager.set_ui_state()` gas label dict bug + restore `opt_weight`/`fast_calc` + validate loaded JSON schema/size, and fix duplicate `test_session_save_restore_round_trip`.
**Acceptance criteria:**
- [x] `1500 Psig`, `550 K`, `600 °F` pass validation; `-100 K` fails
- [x] `ball_valve_kv > 0` adds equivalent valve K-factor in `controllers.py`
- [x] `StateManager.set_ui_state()` displays gas `name` string (not raw dict) and restores `opt_weight`/`fast_calc`
**Verification:**
- [x] Tests pass: `pytest -q tests/test_controllers.py tests/test_state_manager.py` (33 passed)
**Dependencies:** Checkpoint 2
**Files likely touched:** `controllers.py`, `state_manager.py`, `tests/test_controllers.py`, `tests/test_state_manager.py`
**Estimated scope:** Small (4 files)

### Task 3.2: `main.py` Event/State Desync & Warning Banner Fixes
**Description:** Remove `TEntry` `widget.config(bg=...)` `TclError`, use `add="+"` on `flow_type` combobox binding, unify `is_calculating` single source of truth + double-click guard, read submitted `target` in `check_calc_queue`, fix `_update_footer` status string match, surface `phase_info` warnings in `_update_warning_banner`, and add `try/except` in `ReportService.save_report()`.
**Acceptance criteria:**
- [x] Changing `flow_type` in Min Diameter mode toggles length field visibility without overwriting binding
- [x] No `TclError` on `ttk.Entry` focus/key events
- [x] Phase warnings appear in warning banner; double-click cannot spawn parallel calculations
**Verification:**
- [x] Tests pass: `pytest -q tests/test_ui_defaults.py tests/test_services.py tests/test_coverage_phase1.py tests/test_coverage_phase2.py` (83 passed)
**Dependencies:** Task 3.1
**Files likely touched:** `main.py`, `ui/panels/results_panel.py`, `services/report_service.py`, `tests/test_ui_defaults.py`, `tests/test_services.py`
**Estimated scope:** Small (5 files)

### Task 3.3: `translations.py` Missing/Duplicate Key Cleanup & Parity Test
**Description:** Add missing `no_data`, `no_profile`, `gas_composition_warning_body`, and all 27 missing `t()` keys in both TR and EN; remove 3 duplicate EN `tooltip_factor_*` keys; fix `ReportService` and `GasPanel` message calls; add `tests/test_translations.py` verifying TR/EN key parity and code `t()` key coverage.
**Acceptance criteria:**
- [x] Zero missing `t()` keys across source files; zero duplicate keys in `TRANSLATIONS`
- [x] `TRANSLATIONS["tr"].keys() == TRANSLATIONS["en"].keys()`
**Verification:**
- [x] Tests pass: `pytest -q tests/test_translations.py tests/test_services.py tests/test_reporting.py` (39 passed)
**Dependencies:** Task 3.2
**Files likely touched:** `translations.py`, `ui/panels/gas_panel.py`, `services/report_service.py`, `tests/test_translations.py`, `tests/test_services.py`
**Estimated scope:** Small (5 files)

### Checkpoint 3: Phase 3 Complete
- [x] All UI, controller, state, and translation tests pass (300 passed)
- [x] Manual/automated `Sm³/h` and `kg/s` flow parity verified (`test_flow_unit_regression.py` passed)

---

## Phase 4: Performance & Ponytail/Lean Cleanup

### Task 4.1: CoolProp & Thermodynamic Cache Optimization
**Description:** Remove wasted eager `detect_phase(..., state=None)` in `calculate_coolprop_properties`, reuse `next_phase` across segments and skip redundant thermo calls in incompressible gas mode, and add `@functools.lru_cache` to `get_pure_component_props`.
**Acceptance criteria:**
- [x] No eager `detect_phase` on CoolProp cache miss; segment loop reuses phase across boundaries
- [x] `get_pure_component_props` cached with `lru_cache`
**Verification:**
- [x] Tests pass: `pytest -q tests/test_calculations.py tests/test_accuracy_benchmarks.py tests/test_pyaga8.py` (40 passed in 15.89s)
**Dependencies:** Checkpoint 3
**Files likely touched:** `calculations.py`, `thermo/utils.py`
**Estimated scope:** Small (2 files)

### Task 4.2: Dead Code, Legacy Config/Assets & Dependency Cleanup
**Description:** Delete unused `assets/` directory and legacy `Gas Flow Calc/config.json`, `Gas Flow Calc V6.1/config.json`; remove unused `Pillow` from `requirements.txt` and move dev/benchmark deps (`pytest*`, `fluids`) to `requirements-dev.txt`; remove duplicate inner helper defs (`calculate_pipe_weight_api5l`, `nd_sort_key`) and unused imports in `calculations.py` and `main.py`; prune dead `translations.py` legacy keys; tag `@pytest.mark.ui` / `@pytest.mark.coolprop` markers cleanly.
**Acceptance criteria:**
- [x] `assets/`, `Gas Flow Calc/config.json`, and `Gas Flow Calc V6.1/config.json` removed
- [x] `requirements.txt` runtime-only (no `Pillow`/`pytest*`/`fluids`); `requirements-dev.txt` holds dev/benchmark packages
- [x] Duplicate nested helpers and unused imports removed cleanly
**Verification:**
- [x] Full suite passes: `pytest -q` (300 passed in 22.74s)
**Dependencies:** Task 4.1
**Files likely touched:** `requirements.txt`, `requirements-dev.txt`, `calculations.py`, `main.py`, `config.json`, `assets/` (deleted), `Gas Flow Calc/` (deleted), `Gas Flow Calc V6.1/` (deleted)
**Estimated scope:** Medium (5+ files)

### Checkpoint 4: Final Release Readiness
- [x] Full `pytest -q` passes cleanly (300 passed in 22.74s, 68% total coverage)
- [x] `git status` and `git diff` reviewed cleanly

---

## Phase 5: `main.py` Simplification, Unused Translation Keys & UI/Updater Tests

### Task 5.1: `main.py` & `controllers.py` Simplification
- [x] `GasFlowController.__init__` accepts shared `calculator` instance (`main.py` passes `self.calculator`)
- [x] Removed dead `ball_valve_cv`, `get_float_value`, and `get_int_value` from `main.py`

### Task 5.2: Prune Unused Translation Keys
- [x] Removed 59 unused keys from both TR and EN in `translations.py`
- [x] `pytest -q tests/test_translations.py` passes (4 passed)

### Task 5.3: Additional Updater, `UpdateService`, `ui/graphs.py` Tests & Weak Test Fixes
- [x] Added `_obfuscate_token`/`_deobfuscate_token` and `_get_selected_release_asset` tests in `tests/test_updater_ssl.py`
- [x] Added `silent_check`, `check`, and `download_latest` tests in `tests/test_services.py`
- [x] Added `show_graphs` tests (`None`, empty profile, `light`/`dark`/`contrast`) in `tests/test_ui_defaults.py`
- [x] Strengthened weak assertions in `tests/test_coverage_phase1.py` and `tests/test_coverage_phase2.py`

### Checkpoint 5: Phase 5 Complete
- [x] `pytest -q` passes completely (306 passed in 22.70s, 70% total coverage)
