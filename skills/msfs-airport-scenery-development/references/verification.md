# Verification

## Select checks

Use the highest applicable tier. Start with the cheapest check that can expose the reported fault. Reuse an earlier pass only for the same acceptance criterion, inputs, dependencies, tools, settings and relevant environment with accessible evidence. Reopen unknowns. A prior failure or an untested case never qualifies.

| Tier | Trigger | Required scope |
|---|---|---|
| Local | One isolated asset, field or document | Diff the allowed change, run its static check and one unaffected control. Escalate unresolved visual questions only. |
| Linked | Shared asset, interface or operational change | Trace consumers transitively. Repeat affected checks, boundary controls and relevant simulator actions. |
| Full | Critical system, uncertain widespread impact or release | Cover all applicable gates and acceptance routes on the candidate. Recheck final packaging for distribution. Exclude only documented absences. |

For repeatable projects [triage](tools.md#test-selection) suggests reusable evidence. It cannot establish scope. Add project-specific dependencies.

| Changed input | Reopen at minimum |
|---|---|
| Runway frame or ownership | Pavement, starts, routes, exclusions, light extensions, PAPI and navigation |
| Grade or deformation | Wheels, shoulders, turn pads, buildings, bridge joints, lamp heads and feet |
| Stand key, stop or aircraft datum | Paint, graph, spawn, door, bridge, service, pushback and neighbor clearance |
| Jetway rig, hood or sleeve | Apply [jetway acceptance](#jetway-acceptance) to affected installations. Trace shared controls to every variant. |
| Atlas, LOD, material or emitter | Shared models, range transitions, weather and performance where affected |
| Operator only or package rename | Protected fields, matching and final inventory. Check service selection or loading. |

## Offline and build

1. Freeze the active variant, tool versions, seed and input hashes. Reuse generators and dependencies. Batch changed models, LODs and maps, then descriptors, stable GUIDs, placements and airport XML. Regenerate in isolation.
2. Run relevant [checks](tools.md) and the matching [glTF validator](sources.md). Compare exported meshes with source. Verify expected counts and inspect only flagged items in detail.
3. Apply the [Blender preview rules](models.md#blender-previews) before queuing images. Label offline approximations. Keep unresolved visual or runtime checks pending.
4. Inspect build wrappers. Package Tool can launch the simulator. When authorized, target one Project XML with isolated output and temporary paths. Record command, versions, timestamps and logs. Check exit code **and** same-run report, validator, warnings, manifest, layout, groups and textures. Where supported, sample compiled geometry and references from owned output.
5. For installation close the simulator, back up the active package and profiles and verify one resolved installation, no stale BGLs or links and a rollback path. If unavailable, hand off reproducible inputs.

## Simulator and flight checks

Group pending cases by candidate, aircraft and weather. Combine compatible actions into one circuit. Test blockers first. Use stock, candidate alone and individual add-ons as controls when ownership is uncertain. Log conditions, expected and observed results once in [test runs](../assets/test-runs.csv). Save a failure location or short trace instead of repeated galleries.

| Route | Inspect applicable features |
|---|---|
| A. Map and spawn | Starts, parking keys, loaded path, heading, wheels, door side, facade and tower |
| B. Taxi in and push | Compare direct spawn. Test native docking, seal, retract, reconnect and reload. Separately test GSX, withdrawal, both push directions, final nose heading, disconnect and tug return. |
| C. Taxi and takeoff | Both directions at each junction, signs, openings, holds, AI, tracks, shoulders, turns, drains, windsocks and grass edges |
| D. Both finals | Day and night, far through threshold. PAPI transitions, sectors, sequence, gaps, glare and low visibility. Verify applicable ILS identification, localizer and glide capture against the active cycle. |
| E. Night return | Centerline, edges, guards, illuminated signs, apron coverage, windows and lettering. Check near, far and reverse views. |
| F. Range and recovery | Cockpit, window and ground LOD transitions, wet or snow conditions where relevant. Compare warmed CPU/GPU frame times, lows and VRAM at fixed settings. Test reload and removal. |

## Jetway acceptance

Required for operational jetways. Keep incomplete evidence visible in [test runs](../assets/test-runs.csv).

1. **Offline per stand.** Reconcile the [eligible fleet](jetways.md#stand-coverage) with all variants, parking modes, exclusions and unknowns. Require [positive design margins](jetways.md#motion-envelope), full approach and return, physical clearances, [seal replay](jetways.md#seal-and-reset), matching LOD controls and correct package bindings. A failed target, skipped path, missing door or unmeasured collision leaves that claim open. Separate add-on and default geometry, AI proxies, public references, envelope samples and GSX sensitivity.
2. **Runtime sampling.** Cover distinct installations and the tightest compression, longest reach, low and high sill, limiting angles and clearance risks. Combine cases on representative flyable variants and retain one known good control. Use an available equivalent near an AI extreme and label the gap. Record build, gate, aircraft and version, load, stop, weather, command source and observed steps.
3. **Native first.** Include cold spawn and taxi-in across the sample. Observe call, approach, selected door, sill, pad contact, hold, level floor, wheels, clearance, release, full stow, reconnect and reload. Check LOD transitions and independent neighboring bridges. Then test [GSX separately](operations.md#add-on-aircraft-door-compatibility) where supported. Require actual passenger passage both ways, equipment withdrawal and safe push clearance for those claims.

Reuse unchanged mechanism evidence by [dependency](tools.md#test-selection). Recheck placement, dimensions, grade and fleet at a new site. Reopen the affected cases for changed controls, SDK behavior, aircraft, profiles or new failure evidence. No automatic render or fleet-wide simulator rerun.

## Close a regression

Log general pilot feedback at the reported build and scope. Leave unspecified stands, aircraft, service modes and individual hood actions unconfirmed. Keep offline motion estimates separate from observed docking and seal results.

Link the [failure and control](../assets/regression.csv). An offline fix must distinguish old and new artifacts. Clearing a simulator symptom requires matched runtime reproduction and neighbor checks. Claim a cause only after isolating alternatives. Keep untested actions explicit and preserve the last pass.
