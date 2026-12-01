# Implementation Plan: Deep Audit Fixes & Hardening (v6.7.3+)

## Overview
Deep audit of `Natural Gas Flow Calc` (v6.7.3) identified 20 prioritized findings across physics/thermodynamics accuracy, updater & authentication security, UI/state consistency, translations, performance, and dead-code cleanup. Work is broken into 4 vertical phases following `AGENTS.md` (TDD + Ponytail minimal diff).

## Architecture Decisions
- **`ball_valve_kv` integration (Phase 3):** Retain `ball_valve_kv` in UI/state and integrate it into `controllers.py` total K-factor calculation rather than deleting it.
- **Dead asset & legacy config removal (Phase 4):** Delete unused `assets/` directory and legacy `Gas Flow Calc/config.json`, `Gas Flow Calc V6.1/config.json`; remove unused `Pillow` and split test/benchmark dependencies (`pytest*`, `fluids`) into `requirements-dev.txt`.
- **GERG-88 & CoolProp `CV0MASS` findings:**
  - `pygerg.sgerg()` returns `molar_density` in `kmol/m³` (not `mol/m³`) and expects ISO 6976 0°C/1 atm superior calorific value `hs` (MJ/Nm³). `calculations.py` will multiply `molar_density_kmol * MW_mix` and use normalized 0°C/1 atm HHV keys.
  - CoolProp `CP.PropsSI("CV0MASS", ...)` raises `ValueError` in CoolProp 6.x; ideal-gas `cv_i` is computed via Mayer's relation `cp_i - R_J_MOL_K / MW` across `eos/models.py` and `calculations.py`.
- **Unit converter passthrough:** `constants.py` keeps unknown-unit passthrough (covered by `tests/test_unit_conversions.py`) while normalizing temperature unit case/degree symbols.

## Task List

### Phase 1: Calculation Engine & Physics Fixes (Calculation Agent + TDD)
- [x] Task 1.1: EOS & Empirical Flow Models Physics Fixes (`eos/models.py`, `eos/solver.py`, `flow/utils.py`)
- [x] Task 1.2: Flow Units, GERG-88, Max-Length, Min-Diameter & Constants Fixes (`calculations.py`, `constants.py`, `pipe/selector.py`)
- [x] Checkpoint 1: Full `pytest -q` suite passes with new physics & edge-case regression tests (276 passed)

### Phase 2: Security & Updater Hardening (Security + QA Agent)
- [x] Task 2.1: Updater Integrity, URL/CLI & ZIP Extraction Hardening (`updater.py`, `services/update_service.py`)
- [x] Task 2.2: Auth, Lockout, Token Storage & Config Permissions Hardening (`auth.py`, `app_paths.py`, `requirements.txt`)
- [x] Checkpoint 2: Security regression tests & full `pytest -q` pass (289 passed)

### Phase 3: UI, State Management, Validation & Translations (UI Agent)
- [x] Task 3.1: Post-Conversion Validation, `ball_valve_kv` Integration & `StateManager` Fixes (`controllers.py`, `state_manager.py`)
- [x] Task 3.2: `main.py` Event/State Desync & Warning Banner Fixes (`main.py`, `ui/panels/results_panel.py`, `services/report_service.py`)
- [x] Task 3.3: `translations.py` Missing/Duplicate Key Cleanup & Parity Test (`translations.py`, `ui/panels/gas_panel.py`, `services/report_service.py`, `tests/test_translations.py`)
- [x] Checkpoint 3: All UI, controller, state, translation tests pass + `Sm3/h` & `kg/s` scenarios verified (300 passed)

### Phase 4: Performance & Ponytail/Lean Cleanup (QA + Ponytail)
- [x] Task 4.1: CoolProp & Thermodynamic Cache Optimization (`calculations.py`, `thermo/utils.py`)
- [x] Task 4.2: Dead Code, Legacy Config/Assets & Dependency Cleanup (`requirements.txt`, `requirements-dev.txt`, `calculations.py`, `main.py`, `assets/`, legacy `config.json`)
- [x] Checkpoint 4: Final `pytest -q` green, clean diff, updated coverage report (300 passed in 22.74s, 68% coverage)

### Phase 5: `main.py` Simplification, Unused Translation Keys & UI/Updater Tests
- [x] Task 5.1: Share single `GasFlowCalculator` instance with `GasFlowController` and remove dead `ball_valve_cv` / `get_float_value` / `get_int_value` (`controllers.py`, `main.py`)
- [x] Task 5.2: Prune 59 unused legacy keys from TR/EN `translations.py` (`translations.py`)
- [x] Task 5.3: Add token obfuscation, asset selection, `UpdateService`, and `show_graphs` tests + fix weak assertions (`tests/test_updater_ssl.py`, `tests/test_services.py`, `tests/test_ui_defaults.py`, `tests/test_coverage_phase1.py`, `tests/test_coverage_phase2.py`)
- [x] Checkpoint 5: Full `pytest -q` green (306 passed in 22.70s, 70% total coverage)

## Risks and Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| Fixing SRK/Weymouth/Panhandle/GERG-88 changes outputs vs old benchmarks | Medium | Cross-check against CoolProp and `test_accuracy_benchmarks.py` tolerances |
| Importing `thermo.utils` inside `flow/utils.py` creates circular import | Low | `thermo/utils.py` only imports `constants` and `data`; verify via `pytest` |
| Strict updater SSL/URL/hash checks break existing mocked tests | Medium | Update/extend updater unit tests alongside hardening |
| `TEntry` style/binding changes affect Tk tests on headless CI | Low | Run Tk tests locally and verify `@requires_tk` guards |

## Open Questions
- None (scope, `ball_valve_kv` integration, and `assets/` + legacy `config.json` deletion confirmed by user).
