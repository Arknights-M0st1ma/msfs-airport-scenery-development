# Airport development and acceptance

For a full airport, start at 01. For a reported fault, start at 11 and return to the earliest affected stage. Run independent work in parallel. Reuse the existing project records or copy the [gate ledger](../assets/gates.csv). Record the variant, reviewer, evidence, untested scope, risks and conditions that reopen a decision.

For each applicable stage, require the checks below before calling that stage complete. Record a failure and its impact before copying a flawed sample across the airport. Mark unavailable runtime checks **untested** and give the reason for anything marked **not applicable**. Use a short, repeatable route from final approach through one runway entry and one stand to the terminal frontage.

## Establish the baseline

| Stage and inputs | Work product | Required check | If it fails |
|---|---|---|---|
| 01 Research · target date, user scope, prior deliveries | Reconcile source, issues, test records and installed artifact. Inventory local charts, orthophotos and photos before filling specific gaps. Record dates and rights. | Trace each critical claim to evidence. Separate reference-only, derivative and redistribution rights. Quarantine unclear inputs. | Check chart effective dates, construction phases and shared positions with [survey guidance](survey.md). |
| 02 Coordinates · thresholds, reference points, elevation sources | Declare horizontal and vertical datums, units, axis, true heading and handedness. Reserve independent measurements for validation. | Verify length, width, offsets and at least three independent non-collinear points within the project's error budget. Include a lateral control. Separate thresholds from pavement ends and stop lines. | Check lat/lon order, geoid, unit conversions and reflection. Inspect [axis residuals](survey.md#axis-residuals). |
| 03 Stock ownership · baseline facilities, add-ons and boundary | Fill the [layer inventory](../assets/ownership.csv). Map exclusions, dependencies, retained objects and rollback. | Every deletion has a replacement or a documented reason. Check intact neighbors, navigation and services. | Identify the source, object class, anchor and airport-level definition. Use [exclusion tests](surfaces.md). |

## Prove a representative area

| Stage and inputs | Work product | Required check | If it fails |
|---|---|---|---|
| 04 Architecture · roof, facade, ground and bridge controls | Build one facade and bridge interface. Locate doors, canopy, sills, columns, hangar openings and signs. Reimport the export. | Airside and landside faces agree with photos. Foundations meet grade. Check the fixed corridor, pivot and moving envelope. | Check handedness and negative scale for a full reversal. Check local origins and both ground samples for a displaced joint. |
| 05 Environment · observation route, dimensions and budgets | Prioritize nearby GSE, vehicles, static aircraft and edge transitions. Compare clay, textured and reloaded LODs from fixed views. | Check silhouettes, wheel contact, UVs and livery continuity. Leave clearance for doors, rotors, service, pushback and emergency access. | Isolate the first bad LOD, then inspect material, atlas sampling, mip levels and compression. See [models](models.md). |
| 06 Pavement and network · orthophoto, effective stand chart and ownership | Derive or check paint, route graph and light locations against shared curves. Record each entry, mandatory sign, stop and aircraft reference. | Test tangents, full stripe width and visibility from both sides. Check spawn counts, stand keys, parking paths and bindings. For owned graphs, verify runway reachability and required holds. | Isolate underlying, custom and automatic paint. Compare aircraft reference with nosewheel and door coordinates. See [diagnostics](troubleshooting.md). |

## Integrate and verify

| Stage and inputs | Work product | Required check | If it fails |
|---|---|---|---|
| 07 Terrain, lighting and navigation · complete paved footprint, profile, nav sources | Sample paths and cross sections, freeze terrain and record the vertical datum. Recompute edge, centerline, threshold, approach and PAPI rows, supports and light origins. | Cover outer shoulders, turn pads, taxi junctions and foundations. Resolve abrupt changes. Check both extended axes, navigation references and one owner per light function. | Separate terrain penetration, beam direction, occlusion, LOD and navigation cycle. See [lighting](lighting.md). |
| 08 GSX · accepted stands, fleet, operators and obstacles | Author a site-specific profile. Separate operator, handler and caterer. Map service withdrawal, boarding mode and pushback endpoints. | Compare each section, stop, heading, jetway and swept envelope. Preserve unrelated fields and identify small clearance margins. | Verify the active profile. Test stock service and GSX separately using [operations](operations.md). |
| 09 Offline checks and build · frozen variant, cameras and tool versions | Run applicable [checks](tools.md), reimport exports and compare fixed views. When authorized, build into a fresh output and inspect matching reports and files. | Record expected and observed counts. Resolve errors, wrong variants, broken references and unexpected empty graphs. Classify all warnings. Verify the unique loading path before deployment. | On a zero exit with missing output, inspect the detailed report, active groups and stale caches. If building is unavailable, hand off the source. |
| 10 Simulator · reversible install, platform, aircraft and weather matrix | Run the [flight checks](verification.md#simulator-and-flight-checks). Compare stock and candidate, then enable each relevant add-on separately. | Record the exact configuration and result for every claimed function. Keep failed and untested cases separate. | Distinguish map, AI, native service and plug-in behavior from appearance. |
| 11 Regression · failure evidence, matching sources and last pass | Log the [reproduction](../assets/regression.csv), change one variable and repeat with a negative control. Link the [test run](../assets/test-runs.csv). | Same conditions no longer reproduce the symptom and adjacent functions still work. Keep runtime status open if evidence stops at export or build. | Recheck the loaded path and hash. Revert the isolated change and compare with the prior pass. |
| 12 Release · candidate inventory, rights, flight results and compatibility | Verify each deliverable using the [release checklist](release.md#release-checks). Rehearse restore. Put explanatory text on the Flightsim.to page. | Confirm independent installation layout, final hashes, rights, rollback and outstanding runtime limits. Publish only within authorization. | Check package identity, index references and optional downloads. Verify hosted bytes again after upload. |

## Reopen dependent checks

| Change | Repeat |
|---|---|
| Datum, threshold or runway ownership | Mesh seams, graph, starts, course references, extensions, PAPI, exclusions and reload |
| Terrain, profile, falloff or priority | Wheel tracks, outer pavement, lamp heads and feet, sills, rotundas, ground objects, fence and roads |
| Stand number, heading, aircraft reference or stop | Paint, parking keys and edges, spawn and taxi-in, door types, boarding, pushback and neighbors |
| Atlas, LOD, geometry or emitter origin | All shared users, compiled variants, fixed distances, night, rain, snow, frame time and memory |
| Operator, package ID or distribution contents | List allowed differences first. Compare all protected fields, documents and bytes. Recheck loading and profile matching as needed. |

Keep airport-specific fixes in the project's evidence record. A proven method transfers only when its preconditions hold.
