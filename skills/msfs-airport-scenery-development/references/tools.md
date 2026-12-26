# Offline tools

Python 3.9+ standard library. Keep scripts together and run from the skill root on [permitted inputs](survey.md#rights-before-use) only. Replace example paths. Write outputs to the project. Use `-X utf8` when needed. Checks return JSON. Inspect warnings and omissions even on success. Only initialization, model generation, self-tests and `--zip` write directly.

[Setup and evidence](#project-setup-and-sources) · [Survey](#coordinate-checks) · [SDK and terrain](#sdk-inputs) · [UV](#lod-and-uv-checks) · [Floodlights](lighting.md#floodlight-tools) · [Jetways](jetways.md#tools) · [GSX](#gsx-profiles) · [Package](#community-packages) · [Delivery](#delivery-receipts) · [Regression](#test-selection)

## Project setup and sources

```sh
python -B scripts/init_project.py ../work --mode new
python -B scripts/audit_evidence.py ../work/evidence/evidence.csv --handoff ../work/evidence/needs.csv --as-of 2026-01-15
python -B scripts/audit_evidence.py ../work/evidence/evidence.csv --handoff ../work/evidence/needs.csv --as-of 2026-01-15 --module lighting
python -B scripts/audit_evidence.py ../work/evidence/evidence.csv --find apron --as-of 2026-01-15
python -B scripts/audit_evidence.py ../work/evidence/evidence.csv --related ../work/source/airport/facilities.csv
python -B scripts/audit_evidence.py ../work/evidence/evidence.csv --assets ../work/source/assets.csv --use runtime
```

- Initialize an unused directory in `new`, `enhance` or `port`. Supply only a verified `--ident`. For older projects copy the [needs template](../assets/needs.csv) and append missing `category` and `verified_through` columns to the ledger.
- For [handoff](research.md#production-intake) replace the example date with the project epoch. `--handoff` checks the plan, exact IDs, declared currency, rights and linked ready files. Read `modules` for ready, excluded and gap IDs and `blocked` for causes. Exit 1 leaves affected decisions open. Exit 2 means invalid input. A clean audit cannot establish real coverage or supersession.
- Search the [ledger](../assets/evidence.csv) by ID, subject, claim, view, author, URI, path or hash. Zero matches proves nothing. Omit selectors for a full ledger audit. Keep local files under the ledger directory. Document cache rights in `permission_record` for references. Inspect dates, confidence, review flags and hashes. `--as-of` checks declared inclusive ISO date ranges. Incomplete or expired windows block. Capture dates alone establish no currency.
- `--related` audits the entire ledger and resolves links without certifying use. Triage unrelated failures separately. For actual ingredients use `--assets` with a scoped [asset table](../assets/assets.csv). Separate observations in `evidence_ids` from all embedded or transformed inputs in `material_ids`, including originals. Separate IDs and uses with semicolons. Repeat the table flag for more files.
- Run once per action with `--use author` (include in work), `modify`, `runtime`, `source` or `publicity`. Each input needs `own` or `licensed`, source URI, author, a creation or grant record in `permission_record` and that action in `permitted_uses`. Record terms and attribution for licenses and dependencies. Strict mode checks linked records only. Reconcile actual files and grants independently. Blocked exits 1, bad input 2.

## Coordinate checks

```sh
python -B scripts/geo_check.py ../work/tests/anchors.json --calibrate
python -B scripts/check_axis.py ../work/tests/samples.json --summary
```

Use WGS84 [latitude, longitude] degrees and local ECEF tangent projections within 10 km and below 85° absolute latitude. Recheck legacy linear-scale calibrations. Check heights separately.

Use the [two-end comparison](alignment.md#compare-independent-point-sets) for separate expected and measured files, per-end signed offsets and missing or extra point IDs.

- **Controls.** Pass the `coordinates` object with origin, true axis degrees, optional ordered `axis_endpoints` and points with unique ID and `lat_lon`. Calibration requires three distinct non-collinear controls with independent `expected_m` [along, right] and `tolerance_m`. Omit the flag for conversion. `tested: 0` verifies nothing.
- **Runway.** Use the [axis example](survey.md#axis-residuals) and lateral control. Summary keeps groups and five largest failures.

## SDK inputs

```sh
python -B scripts/audit_sdk.py ../work/sdk/Project.xml --summary
```

- Trace active `AssetDir` groups. Inspect GUIDs, LOD files, external buffers, images, triangle-list counts by filename LOD and estimated PNG cost. `--bitmap-config` requires adjacent descriptors. Validate GLB, extensions, quantization and runtime budgets separately.
- For complete local fixed-wing networks add `--strict-local-network`. Check references, eligible jetway keys and undirected stand-to-runway connectivity. Optional per-airport minima are `--min-parking` (excludes VEHICLE, FUEL and DOCK_GA), `--min-runway-paths` and `--min-jetways`. Use `--check-holds` only where all approaches require holds. Review `--near-m` center proximity, direction, exclusions, light presets, AI and ATC independently.
- Inspect finite inline heights and rectangular dimensions. To catch missing whole rows or tiles use `--heightmap-plan grids.json` with a complete independent list like `[{"file":"Scene/site.xml","index":0,"columns":3,"rows":2}]`. Paths are project-relative, indices zero-based per XML including external tiles. Inspect external data separately. Omit summary for full warnings and tiles.

## LOD and UV checks

```sh
python -B scripts/audit_uv.py ../work/sdk/ModelLib --summary
```

Scan a source directory or glTF with local external buffers. Compare filename LOD totals and flagged primitives with XML. `--max-ratio` (0–1) rejects excessive zero-area UVs per primitive, missing UVs, skipped data or no measurable primitive. `--require-base-color` requires measurable base-color UVs throughout. Review intentional samples, missing images, solid colors and unsupported formats separately.

## Jetway tools

Use [fleet index, reach, rig and mesh commands](jetways.md#tools) only for applicable stands.

## GSX profiles

```sh
python -B scripts/audit_gsx.py profile.ini expected.json --baseline approved.ini
```

Compare your own UTF-8 INI with `[general]` against independent fields such as these.

```json
{"gate 1":{"airlinecodes":["AAA"],"hasjetway":true,"pushback":3,
 "position":{"lat":0,"lon":0,"heading":0,"tolerance_m":1,"tolerance_deg":0.3}}}
```

Match stand keys, position and heading reference. Check `unchecked_sections`, operator sets, enums and [routes](operations.md#gsx-pro). Use `--baseline` only for operator edits. It allows general scenario, creator and notes plus stand codes, handling and catering textures.

## Community packages

```sh
python -B scripts/verify_package.py ../run/Packages/package-id --package-id package-id --version 1.0.0 --report ../run/_PackageInt/_RPTErrors.xml --expect scenery/airport.bgl
```

Check one SCENERY folder against manifest, layout, sizes and paths. `--package-id` also checks optional history and total size. Add `--zip ../run/airport.zip` for a new archive and SHA-256 outside the package. Requires version, report and nonempty expected output. Use `--check-zip` instead for byte comparison. Verify SDK success, build identity and installation separately.

## Delivery receipts

```sh
python -B scripts/verify_delivery.py ../release ../review/SHA256SUMS --expect airport.zip --require-member airport.zip/pkg/LICENSE
```

Freeze independent SHA-256 receipts as 64 hex digits, two spaces and a relative path. Repeat flags per download or required nonempty member. Check notice hashes against approved content. Optional `--page-only` flags TXT files except exact required `--keep-txt archive.zip/path.txt` entries. Review nested archives, unlisted files and rights separately. Refresh after approved repacks.

## Test selection

```sh
python -B scripts/triage.py ../work --keys
```

For repeat projects populate `checks` in [project.json](../assets/project.json). Use `static`, `proxy`, `view` or `sim`, exact project-relative files, tool versions, conditions and criteria as in this example.

```json
{
  "grade":{"kind":"static","context":"datum A, audit 2","inputs":["source/grade.csv"]},
  "final":{"kind":"sim","context":"build 1, aircraft A, dusk","inputs":["builds/field.bgl"],"after":["grade"]}
}
```

Run prerequisites first. Save actual status, case ID, returned input SHA-256 and proof path and hash in [test runs](../assets/test-runs.csv). Omit `--keys` on resume. Repeat `--only grade` for changed cases to include consumers and prerequisites without hashing unrelated files. Only the latest matching pass with intact proof and reusable dependencies qualifies. Add new dependencies explicitly. `--full` schedules all declared cases. Planning cannot certify coverage or order [renders](models.md#blender-previews).

## Regression tests

Before writing a generator check this index, then cleared project tools for compatible coordinates, LOD, texture, terrain, marking or build steps. Extend a match first. Promote recurring, proven operations here when reuse saves more than maintenance. Parameterize site data and paths, document inputs and limits, and add small success and failure cases. Keep one-off generators in the project.

```sh
python -B -S scripts/selftest.py ../fresh-test
```

Use a new directory. Inspect `tests/results.json` for synthetic passes and exclusions. Never install fixtures.
