# Offline tools

Run offline from the skill root with Python 3.9+ and its standard library. Examples abbreviate paths. Resolve scripts from the skill root and replace sample data paths with the project's absolute paths outside the skill. Add `-X utf8` if needed. Only setup, rig generation, self-tests and `--zip` write files directly. Checks emit JSON. Nonzero exits need review. Omit `--summary` to inspect details.

## Project setup and sources

```sh
python -B scripts/init_project.py ../airport-work --mode enhance
python -B scripts/audit_evidence.py ../airport-work/evidence/evidence.csv --find "apron"
python -B scripts/audit_evidence.py ../airport-work/evidence/evidence.csv --related ../airport-work/source/airport/facilities.csv --related ../airport-work/source/assets.csv
```

- Initialize an unused directory in `new`, `enhance` or `port` mode. Supply only confirmed `--ident`. Existing projects can map [planning fields](../assets/project.json), ownership, facilities, assets, [test records](workflow.md) and release templates onto current files.
- [Find local evidence](survey.md#reuse-local-evidence) by case-insensitive substring of ID, object, claim, view, author, URI, path or hash. `--find` checks files and rights fields for matches only. Review dates, confidence, `use_scope` and `file_state`. Zero matches is valid. Blocked matches exit 1. Invalid inputs exit 2.
- Omit `--find` to audit the populated UTF-8 [ledger](../assets/evidence.csv). Keep capture and effective dates separate. Keep `reference`, `dependency` and `unknown` out of packages. For `licensed` and `dependency` supply `terms_uri`, `permission_record` and `attribution`. Check all rights including `own` assets separately. A `sha256` requires a matching `local_file` inside the ledger directory.
- Repeat `--related` for populated tables with `id`, `asset_id` or `facility_id` and `evidence_id` or `evidence_ids`. Separate case-insensitive IDs with semicolons, pipes or CSV-quoted commas. Resolve `blocked` by table, line and ID. Investigate `review`.

## Coordinate checks

```sh
python -B scripts/geo_check.py ../airport-work/tests/anchors.json --calibrate
python -B scripts/check_axis.py ../airport-work/tests/samples.json --summary
```

Use WGS84 `[lat, lon]` in degrees, east positive, bearings clockwise from true north. Both planar checks have projection error and a 10 km limit. Check heights separately. Mirrored calibration or excess error returns 1, invalid input returns 2.

- **Controls.** Save the `coordinates` object alone with `origin`, `axis_true_deg`, optional ordered `axis_endpoints` for length and bearing error, and nonempty `points` with `id`, `lat_lon`. Calibration needs three distinct, non-collinear controls with unique IDs, independent `expected_m` as `[along, right]` and `tolerance_m`. Omit `--calibrate` for conversion. `tested: 0` verifies nothing.
- **Runway.** Follow the [axis example](survey.md#axis-residuals) with ordered thresholds and an independent side control. Summary retains group statistics, totals and the five largest errors over tolerance.

## SDK inputs

```sh
python -B scripts/audit_sdk.py ../airport-work/sdk/Project.xml --summary
```

- **Coverage.** Follow `Packages/Package` to supported `AssetDir` groups under the project root. Summary counts warnings and inline heightmaps, showing the first five each. Check XML, duplicate ModelInfo GUIDs, explicit or inferred LOD files, external glTF buffers and images. `--bitmap-config` requires adjacent `image.ext.xml`. Validate GLB, extensions, normals, orientation and compiled output separately.
- **Network.** Art-only projects are allowed. Use `--strict-local-network` for complete fixed-wing data only. It requires an Airport, local references, explicit JETWAY bindings and an undirected route from each aircraft stand to a RUNWAY edge. Review inheritance, light presets, shared keys and `DeleteAirport`. `--near-m 1` screens stand centers only.
- **Strict options.** Empty networks may only warn. Set per-Airport `--min-parking` excluding VEHICLE, FUEL and DOCK_GA, `--min-runway-paths` for unique undirected edges and `--min-jetways` for distinct parking keys. `--check-holds` blocks any stand still reaching a runway after removing HOLD_SHORT and HOLD_SHORT_NO_DRAW nodes. Check doors, clearance, direction, paint and ATC separately.
- **Terrain.** Require finite inline samples whose nonzero count divides evenly by positive Heightmap width in columns. Rectangle width measures ground distance. Compare `inventory.heightmaps` with the [intended grid](survey.md#terrain-handoff) for missing whole rows, transposition, single rows or columns. Check external data separately.
- **Budgets.** Filename LOD totals count triangle lists, excluding strips, fans and instance multiplication. PNG estimates assume 8 bits per pixel with full mips once per active path. Check duplicate content, other formats and runtime residency independently.

## LOD and UV checks

```sh
python -B scripts/audit_uv.py ../airport-work/sdk/PackageSources/ModelLib --summary
```

Supply a directory or glTF 2.0 file. Keep external buffers within the scan root or single file’s parent. Links and remote buffers fail. Summary groups by filename LOD and shows up to five flagged files, blocked first. Compare XML LODs and review absent materials, solid colors, missing UVs, zero-area triangles and intentional point samples.

`--max-ratio` in [0, 1] fails any primitive above that zero-area fraction, missing UVs, skipped data or no measurable primitive. `--require-base-color` requires measurable base-color UVs throughout. Check GLB, compressed or sparse data, images, compiled quantization and mips separately.

## Jetway tools

Copy [the synthetic design](../assets/jetway.json) into the project as `design.json`. Follow the [rig contract](jetways.md#rig-and-art). Use private local output paths. Keep the fleet index outside source control and packages.

```sh
python -B scripts/jetway_fleet.py --addon ../flyable --default ../stock --ai ../traffic --gsx > ../fleet.json
python -B scripts/jetway_reach.py ../design.json ../fleet.json --gsx --summary
python -B scripts/jetway_rig.py ../design.json --out ../Bridge
python -B scripts/jetway_rig.py ../design.json --check ../Bridge
python -B scripts/jetway_mesh.py ../design.json ../Bridge/model/Bridge_LOD00.gltf ../Bridge/model/Bridge_LOD01.gltf
python -B scripts/jetway_rig.py ../design.json --check ../Bridge --hood-fleet ../fleet.json
```

- **Fleet.** Supply disjoint physical roots by source, repeating flags as needed. The scanner reads nested `flight_model.cfg` files, checks index-zero gear and forward left passenger exit, adds the datum in feet, then converts to metres. Review variant identity, inherited fields and every `unresolved` row. Exit 0 means at least one candidate. For iteration supply the same roots and `--reuse ../fleet.json`, redirect to a **different** file. Reuse trusts file identity, size and timestamp. Omit it to refresh hashes.
- **Coverage.** An external fleet replaces inline examples. Run `python -B scripts/jetway_reach.py assets/jetway.json --summary` for a synthetic rehearsal. For verified manual inputs use the example fields and a unique ID per variant with source `addon`, `default`, `ai`, `reference` or `envelope`. `door_rfu_m` is origin-relative right, forward, up. `sill_m` already includes static height. Port yaw is near −90°. Preserve provenance. List missing types in `unresolved` with ID and reason. Both `--gsx` flags enable separate adjacent `gsx.cfg` nose and exit sensitivity where readable. Verify the live profile chain separately.
- **Reach.** Set stress half-ranges, descending gaps through zero, sampling Hz and reserves. `test_normals` adds perpendicular and mirrored normals. `sweep_radius_m` bounds the half-width including appendages against obstacle discs. The solver samples coordinated joint ramps, a level cab and axle-center ground lock on a plane. Reverse follows the same samples. Failed targets skip replay. Exit 1 flags failed sets, unresolved inputs, invalid requested sidecars or uncovered stands. Check `by_source` before totals, span exclusions, first failures and `boundaries` [margin, stand, aircraft, source, mode]. Joint margins use approach and contact, lift and obstacle margins include sampled travel. Check the full report for stow and path failures. The tool cannot infer fleet completeness, full hull clearance or simulator timing.
- **Rig and art.** Example title `Bridge` determines filenames and GUIDs. Generate into a new directory. Run `--check` for named parents, TRS, curves, controls and graph. Only after adding art, supply every LOD to the mesh check. It measures Sill, Contact, Rolling, Tunnel, Extend and optional SleeveDetail3 against `tolerance_m` and the measured `mouth_m` [clear half-width, bottom Y, top Y]. Require rigid glTF with external float data. Check packed geometry and unsupported sources separately. Register the completed SimObject asset group and verify [airport bindings](operations.md#jetway-integration).
- **Seal.** Use material `SealFoam` on both Deployment meshes and Top_Vertical. With verified tracks, `--hood-fleet` samples pad travel and vertical overlap through deploy, hold and return at 30 Hz. Use the stand fleet. Review missing, clipped or stationary inputs and lost overlap. These projections cannot establish contact or passage.

## GSX profiles

```sh
python -B scripts/audit_gsx.py profile.ini expected.json --baseline approved.ini
```

Use your own UTF-8 INI with `[general]`. Match editor sections to stands by position, heading and parking key. Avoid inferring names from XML indices. Include only independently verified fields in expectations like this synthetic case.

```json
{"gate 1":{"airlinecodes":["AAA","BBB"],"hasjetway":true,"pushback":3,
 "position":{"lat":0,"lon":0,"heading":0,"tolerance_m":1,"tolerance_deg":0.3}}}
```

Compare space-separated three-letter operator codes as a set (`[]` means none), jetway 0/1 and `this_parking_pos` by spherical distance and wrapped heading with a common reference. Verify pushback enums and `unchecked_sections`. Use `--baseline` for operator edits only. It permits changes to general scenario, creator and notes, plus stand airline codes and handling and catering textures. Check [scripts, providers and routes](operations.md) separately.

## Community packages

```sh
python -B scripts/verify_package.py ../run/Packages/package-id --version 1.0.0 --report ../run/_PackageInt/_RPTErrors.xml --expect scenery/airport.bgl
```

- One SCENERY directory needs root `manifest.json` and `layout.json`. Check paths, sizes, duplicates and extras. `--package-id package-id` checks folder name, optional ContentHistory path and ID, and any declared total against layout payload size.
- Append `--zip ../run/airport.zip` to create a verified archive and `.sha256` at unused paths outside the package. Requires version, matching XML report without RPTError and at least one nonempty `--expect` output. Retry interrupted builds at fresh paths.
- Use `--check-zip ../run/airport.zip` instead to compare names, sizes and bytes without extraction and report SHA-256. Verify build identity, SDK exit, logs, BGLs and installation separately. Use dedicated checks for multi-package ZIPs, extra documents, other reports and Marketplace exports.

## Delivery receipts

```sh
python -B scripts/verify_delivery.py ../release ../review/SHA256SUMS --expect airport.zip --expect extras/services.zip --page-only
```

Freeze each SHA-256 independently as 64 hex digits, two spaces and a release-relative path per line. Repeat `--expect` for every download. Recheck members and refresh receipts after approved repacks.

For Flightsim.to, place instructions on the listing. `--page-only` flags TXT at every directory depth inside listed ZIPs. Allow required notices by exact path with `--keep-txt airport.zip/pkg/terms.txt`. Missing entries, changed bytes or flagged files exit 1. Invalid input exits 2. Review unlisted files, nested archives, licenses and receipt trust separately.

## Test selection

A `view` case requests visual evidence. Even with `--full`, apply the [preview rules](models.md#blender-previews) before rendering. Group related props in one case and track their shared inputs.

For frequent rebuilds, map existing records to the optional `checks` object of `project.json`. Omit this step for a one-off check. Example entries use project-relative files.

```json
{
  "grade": {"kind":"static","context":"datum A, audit 2","inputs":["source/grade.csv"]},
  "final": {"kind":"sim","context":"build 1, aircraft A, dusk","inputs":["builds/field.bgl"],"after":["grade"]}
}
```

```sh
python -B scripts/triage.py ../airport-work --keys
```

Use `static`, `view` or `sim`. Declare every relevant file under `inputs`, tool versions, conditions and criteria under `context`, and prerequisite case IDs under `after`. Run prerequisites first. Append one row per result in [test runs](../assets/test-runs.csv) using the case ID, returned input_sha256, actual status, relative evidence_path and SHA-256 of that evidence. Never record a pass without executing the test.

Omit `--keys` on resume. Only a matching latest pass with intact proof and reusable dependencies qualifies for review. Missing inputs prevent reuse. Resolve gaps and refresh keys before testing. The plan cannot infer undeclared dependencies or new files. Use `--full` to schedule every declared case for [full verification](verification.md#select-checks). Exit zero means planning succeeded.

## Regression tests

```sh
python -B -S scripts/selftest.py ../airport-work-test
```

Use a fresh directory. Inspect `tests/results.json` for cases, passes and exclusions. Temporary suites also test deliberate failures. Never install fixtures or infer SDK, visual, simulator or service acceptance.
