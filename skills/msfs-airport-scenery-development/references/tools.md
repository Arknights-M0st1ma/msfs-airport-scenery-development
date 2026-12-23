# Offline tools

Use Python 3.9+ with the standard library. Resolve each `scripts/` path from the directory containing `SKILL.md`. Replace example data paths with absolute paths in the project workspace. Keep outputs outside the installed skill. Use `-X utf8` for UTF-8 console I/O when needed.

The tools run locally without the SDK, simulator, network or Git. Initialization, regression tests and explicit ZIP creation write new files. Other checks read inputs and emit JSON. Treat any nonzero exit as a failure. Even on success, review warnings, unmeasured inputs and unchecked sections before recording coverage.

- [Project setup and sources](#project-setup-and-sources)
- [Coordinate checks](#coordinate-checks)
- [SDK inputs](#sdk-inputs)
- [LOD and UV checks](#lod-and-uv-checks)
- [GSX profiles](#gsx-profiles)
- [Community packages](#community-packages)
- [Delivery receipts](#delivery-receipts)
- [Regression tests](#regression-tests)

## Project setup and sources

```sh
python -B scripts/init_project.py ../airport-work --mode enhance
```

Choose `new`, `enhance` or `port`. Supply `--ident` only for a confirmed identifier. Initialization refuses an existing target and creates planning files only. For existing projects map the [template fields](../assets/project.json) onto current records. Treat nulls as open questions.

| Generated file | Record |
| --- | --- |
| `evidence/evidence.csv` | Source, period, claim, uncertainty and permitted use |
| `source/airport/ownership.csv` | Stock behavior, replacement scope and rollback by layer |
| `source/airport/facilities.csv` | Visual and operational objects linked to source IDs |
| `source/assets.csv` | Editable source, variant, export, cameras and acceptance evidence |
| `tests/gates.csv` | [Stage decisions](workflow.md) and checks to reopen |
| `tests/test-runs.csv`, `tests/regression.csv` | Conditions, reproduction, isolated change, negative control and retest |
| `release/release.md` | Delivery inventory, permissions and release status |

Populate the UTF-8 ledger before checking it. Preserve separate capture and effective dates. Add each `--related` only after its table has data.

```sh
python -B scripts/audit_evidence.py ../airport-work/evidence/evidence.csv
python -B scripts/audit_evidence.py ../airport-work/evidence/evidence.csv --related ../airport-work/source/airport/facilities.csv --related ../airport-work/source/assets.csv
```

- Set `use_scope` to `reference`, `own`, `dependency`, `licensed` or `unknown`. Keep reference-only material and dependencies out of the package. Unknown rights block inclusion. For licensed inputs and dependencies supply `terms_uri`, `permission_record` and `attribution`. Reference private records by ID.
- When `sha256` is set, `local_file` must resolve inside the ledger directory. The tool verifies bytes. Check commercial use, derivatives, attribution and the final asset inventory separately.
- Related tables need `id`, `asset_id` or `facility_id` plus `evidence_id` or `evidence_ids`. Separate IDs with a semicolon, a vertical bar or a CSV-quoted comma. Matching ignores case. Empty tables fail. Missing and unresolved links appear in `blocked` with table, line and object ID. Resolve every block and investigate `review` entries.

## Coordinate checks

Save the completed `coordinates` object from `project.json` separately as `tests/anchors.json`. Convert to WGS84 before checking. Use [latitude, longitude] in degrees, east positive. Measure heading clockwise from true north and offsets in metres along the axis and to its right.

```sh
python -B scripts/geo_check.py ../airport-work/tests/anchors.json --calibrate
python -B scripts/check_axis.py ../airport-work/tests/samples.json
```

- Set `origin`, `axis_true_deg` and a nonempty `points` array. Each point has `id` and `lat_lon`. Supply independent `expected_m` as [along, right] and `tolerance_m` for controls. Optional ordered `axis_endpoints` report planar separation, true bearing and signed angle error.
- For calibration use at least three distinct, well-spaced, non-collinear controls with unique IDs. Derive expected values independently of the exporter. A mirrored control triangle or exceeded tolerance exits 1. Invalid or insufficient controls exit 2. Omit `--calibrate` for conversion alone. A result of `tested: 0` verifies no points.
- The local approximation has projection error even within its 10 km limit. Use appropriate geodesy for longer or higher-precision work. Verify heights separately. For runway ends, edges, PAPI and approach extensions use the [axis residuals example](survey.md#axis-residuals). Physical accuracy depends on independent observations and imagery.

## SDK inputs

```sh
python -B scripts/audit_sdk.py ../airport-work/sdk/Project.xml
python -B scripts/audit_sdk.py ../airport-work/sdk/Project.xml --strict-local-network --bitmap-config
python -B scripts/audit_sdk.py ../airport-work/sdk/Project.xml --strict-local-network --min-parking 2 --min-runway-paths 1 --min-jetways 1 --check-holds
```

Start with the active Project XML. The audit follows `Packages/Package` and resolves each supported `AssetDir` from the project root. Keep inputs inside that root. Stage authorized copies of external libraries if needed. Check reported groups and warnings for missing coverage.

- **Resources.** Check XML, duplicate ModelInfo GUIDs, explicit or inferred LOD filenames, glTF external buffer sizes and image references. Enable `--bitmap-config` only where each external image requires an adjacent `image.ext.xml`. Validate GLB internals, normals, extensions, physical orientation and compiled rendering separately.
- **Ownership.** Default mode permits art-only projects without airport records. Use `--strict-local-network` only for a complete local fixed-wing network. It requires an airport, local references, jetway bindings for explicit JETWAY access and an undirected path from each ordinary aircraft stand to a RUNWAY edge. Review inherited or split definitions, special operations, light presets, shared keys and `DeleteAirport` coverage separately.
- **Counts.** Use verified minima per Airport in strict mode. The example counts are synthetic. Strict mode alone may warn about an empty route set. Stand counts exclude VEHICLE, FUEL and DOCK_GA. Runway edges count unique undirected pairs. Jetway minima count distinct parking keys. Verify physical bridges and doors separately. The default `--near-m 1` screens nearby parking centres only. Test wingspan clearance independently.
- **Holds.** Enable `--check-holds` only if all checked stands must pass a runway hold. After testing connectivity, the audit removes HOLD_SHORT and HOLD_SHORT_NO_DRAW nodes and reports starts still reaching the runway. Verify direction, rules, painted positions and ATC behavior in the appropriate environment.
- **Terrain.** Compare `inventory.heightmaps` against the intended grid and [terrain handoff](survey.md#terrain-handoff). Heightmap width counts columns. Rectangle width is a ground dimension. Inline samples must be finite, nonempty and divisible by a positive column count. Complete missing rows and transposition can escape this check. Review external data and single rows or columns independently.
- **Budgets.** `inventory` groups triangle lists by filename LOD suffix. It omits strips, fans and instance multiplication. The PNG estimate counts each active file path once at 8 bits per pixel with a full mip chain. Check duplicate content, other formats and runtime residency separately.

## LOD and UV checks

```sh
python -B scripts/audit_uv.py PackageSources/ModelLib --summary
python -B scripts/audit_uv.py Vehicles/target_LOD01.gltf --max-ratio 0 --require-base-color
```

Start with a model directory. Local glTF 2.0 buffers must be inside the scan root or, for one file, its parent. Links and remote buffer URIs are rejected. Compare `_LOD` filename groups with actual model definitions. Omit `--summary` to locate affected primitives.

Inspect absent materials, missing base-color textures, missing UV sets, skipped representations, zero-area triangles and the subset with all three UVs identical. Review solid colors and intentional single-texel sampling before treating a flag as a defect. Check GLB, compressed or sparse data with suitable tools. This audit does not decode images.

Use `--max-ratio` in [0, 1] to block any primitive above that zero-area ratio, missing UVs, skipped data or a run with no measurable primitive. Add `--require-base-color` only when every primitive must have measurable base-color UVs. Compare the same asset family across source LODs, compiled quantization, mip levels and viewing distances.

## GSX profiles

```sh
python -B scripts/audit_gsx.py profile.ini expected.json
python -B scripts/audit_gsx.py profile.ini expected.json --baseline approved.ini
```

Use your own UTF-8 INI with a `[general]` section. Build expectations independently from airport stands and current operators. Key each object by actual INI section name and include only verified fields. The values below are synthetic.

For example, match a `TaxiwayParking` with `name="GATE"`, `number="1"` and no suffix to the GSX editor's `[gate 1]` by position and heading. Copy the verified latitude, longitude and true heading into `position`. Confirm the associated `Jetway` parking key before setting `hasjetway`. For an apron prefix, suffix or shared bay, confirm the exact section in the editor. Never infer it solely from the XML index. Check operators and pushback against separate operational records.

```json
{
  "gate 1": {
    "airlinecodes": ["AAA", "BBB"],
    "hasjetway": true,
    "pushback": 3,
    "position": {"lat": 0, "lon": 0, "heading": 0, "tolerance_m": 1, "tolerance_deg": 0.3}
  }
}
```

Match space-separated three-letter operator codes as a set. An empty array expects no assignment. The tool compares `hasjetway` to 0 or 1 and `position` to `this_parking_pos` using spherical distance and wrapped heading error. Use the same heading reference. Verify pushback enum meanings against the installed version. Review `unchecked_sections`.

For operator-only edits, `--baseline` permits changes to general scenario, creator and notes plus stand airline, handling and catering texture fields. It compares the remaining parsed INI keys and values. Check provider liveries, script logic, service paths and clearances [separately](operations.md). The tool never imports profile code.

## Community packages

```sh
python -B scripts/verify_package.py ../run/Packages/package-id --version 1.0.0 --expect scenery/airport.bgl
python -B scripts/verify_package.py ../run/Packages/package-id --version 1.0.0 --report ../run/_PackageInt/_RPTErrors.xml --expect scenery/airport.bgl --expect scenery/models.bgl --zip ../run/airport-test.zip
python -B scripts/verify_package.py ../run/Packages/package-id --package-id package-id --check-zip ../run/airport-test.zip
```

Use one SCENERY directory with root `manifest.json` and `layout.json`. The tool checks listed files, sizes, duplicates, path safety and extras. Supply the actual version, nonempty required files and the same build's XML error report. Verify build identity, SDK exit status, logs, BGL references and active installation separately.

- `--package-id` validates the directory name, any ContentHistory path and package identity, and any declared total against the layout payload sum. Confirm that the package follows this size convention.
- `--zip` requires `--version`, `--report`, at least one `--expect` and unused ZIP and checksum paths outside the package. A report containing RPTError fails. Treat interrupted outputs as invalid. Retry at a fresh destination.
- `--check-zip` compares existing members, sizes and contents against that directory without extraction and reports the archive SHA-256. Compare that hash against the frozen delivery record below. Check multi-package distributions or additional root documents against their own member lists. Use official validators for other report formats, signed or layered Marketplace packages.

## Delivery receipts

```sh
python -B scripts/verify_delivery.py ../release ../review/SHA256SUMS --expect airport.zip --expect extras/services.zip --page-only
```

Use an independently frozen list with a 64-digit hexadecimal SHA-256, two spaces and a path relative to the release root on each line. Supply each required main or optional download via `--expect` to catch omissions. Check the archive members and regenerate receipts after every approved repack, even if the profile contents remain unchanged.

For Flightsim.to, put instructions on the listing. Omit explanatory TXT files from scenery and optional ZIPs. Use `--page-only` to flag TXT members at any directory depth in listed ZIPs. Review required license notices and runtime files individually. Allow an exact path only when required, for example `--keep-txt airport.zip/pkg/terms.txt`.

Exit 1 indicates missing entries, changed bytes or flagged TXT files. Exit 2 signals invalid input. The tool removes nothing. Inspect unlisted files, nested archives, optional member lists, license obligations and trust in the receipt separately.

## Regression tests

```sh
python -B -S scripts/selftest.py ../airport-work-test
```

Use a new directory. Review `tests/results.json` for `cases`, `passed` and exclusions. Additional suites use temporary directories. Fixtures exercise valid and deliberately broken examples. Never install them or count results as SDK, visual, simulator or service acceptance.
