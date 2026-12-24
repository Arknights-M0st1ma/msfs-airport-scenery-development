# Verification

## Select checks

Start with the cheapest discriminating check. Use the highest applicable tier. Reuse only matching passes with intact proof for the same inputs, criteria, tools, settings and environment. Reopen unknowns.

| Tier | Trigger and required scope |
|---|---|
| Local | Isolated edit. Check the allowed diff, static result and one unaffected control. |
| Linked | Shared asset, interface or operational change. Trace consumers, check boundaries and require fresh observations for affected runtime actions. |
| Full | Critical system, widespread or uncertain impact, or release. Account for every applicable gate on the candidate. Verify final packaging. |

[Plan dependencies](tools.md#test-selection) explicitly. A full review still permits valid unchanged evidence.

| Change | Reopen |
|---|---|
| Source or permission | Affected measurements, derived assets, notices and delivery channels |
| Runway frame or ownership | Pavement, starts, routes, light axes, exclusions and navigation |
| Grade | Wheels, shoulders, foundations, joints, lights and feet |
| Stand, stop or datum | Paint, routes, spawn, access, services, push and neighbors |
| Rig, aircraft or profile | [Jetway acceptance](jetways.md#acceptance) where affected, services and reset |
| Shared atlas, LOD or emitter | Consumers, transitions, weather and performance |
| Operator or package rename | Protected fields, matching, inventory and loading |

## Offline and build

1. Freeze variant, seed, tools and hashes. Check [input rights](survey.md#rights-before-use). Regenerate changed models and maps, then descriptors, stable GUIDs, placements and airport XML in isolation.
2. Compare source and export. Run applicable [checks](tools.md) and [glTF validator](sources.md). Inspect warnings and exceptions. Apply [preview limits](models.md#blender-previews) only for unresolved visual questions.
3. Inspect Package Tool wrappers for automatic launches and follow the [build session limits](../SKILL.md). Target one Project XML with fresh output and temporary paths. Record command and versions. Verify exit status, same-run report, validator results, warnings, expected groups, textures and inventory offline. Compare permitted compiled output with source.
4. Before authorized installation ensure the simulator is closed and back up the active package and profiles. Verify one resolved installation, no stale links or BGLs and a rollback path. Otherwise deliver reproducible inputs.

## Simulator and flight checks

Group pending checks for the user by build, aircraft and conditions. Prioritize blockers. Compare stock and isolated candidate controls before relevant add-on combinations. Log expected and observed results once in [test runs](../assets/test-runs.csv), with a short trace or marked view for failures.

| Route if applicable | Check |
|---|---|
| Map and spawn | Loaded path, starts, keys, heading, wheels, door side and facade |
| Taxi in and push | Direct spawn comparison, [native and GSX service](operations.md#gsx-pro), authorized push directions, withdrawal and tug return |
| Taxi and takeoff | Each permitted direction, holds, signs, openings, AI, tracks, shoulders, turns and windsocks |
| Approaches | Usable ends, day and night, approach sectors, sequence, gaps, low visibility and applicable nav indications |
| Night return | Centerlines, edges, guards, signs, apron coverage and windows near, far and in reverse |
| Range and recovery | Cockpit, passenger and ground LOD transitions, local wet or seasonal conditions, matched warmed CPU/GPU frame times, lows, VRAM, reload and removal |

## Close a regression

Distinguish measurement, proposal, offline check, proxy and observation. Keep general feedback at its reported build and scope. An unspecified mode or aircraft remains unconfirmed.

Link [failure and control](../assets/regression.csv). Distinguish old and new artifacts. Clear runtime symptoms with matched observations and affected neighbors. Claim a cause only after isolating alternatives. Preserve the last pass.
