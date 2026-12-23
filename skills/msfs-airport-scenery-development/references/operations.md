# Airport definitions, navigation and ground services

## Choose the scope of replacement

1. Record simulator and SDK builds, nav cycle, add-ons, aircraft, stock facilities and views. For authorized SimConnect reads check headers, structure sizes, indices, counts, units and enums. Derive offset signs from known landmarks.
2. Test stock inheritance or define new operations. Verify identity, matching, boundaries and exclusions in [Airport XML samples](sources.md). Assign layer owners.
3. If inheriting parking, test one stand. If unresolved, check keys, containers, scope and asset groups. Keep native bridges, add fixed connectors or isolate an authorized local network. Avoid reconstruction from incomplete summaries.
4. Map each `DeleteAirport` flag to replacement or removal, affected services, rollback and nearby survivors. Review aprons, paint, projections, taxiways, jetways, runways, starts and [object exclusions](surfaces.md#exclusion-tests) separately. Protect navigation, procedures and ILS references.

## Runway and navigation checks

- Per end verify [survey control](survey.md), threshold, true bearing, designator and suffix, width, grade, starts, displacement, overrun, declared distances, restrictions, lights and PAPI. Check transparency, automatic markings, centerline lights and route drawing independently. Test World Map starts, taxi, turns and landings where supported.
- Log applicable LOC, glide path, ILS/DME, VOR/DME, NDB and weather aids by ID, position, elevation, frequency, date and status. Separate models, references and signals. Do not infer a ground station from a GNSS procedure. Compare stock and candidate procedures, tuning, LOC and glide indications on one aircraft and cycle. Isolate add-ons. Verify datums before moving aids.

## Stand and route geometry

1. Check dates on charts and pushback diagrams. Use rounded coordinates for identification and registered imagery for nosewheel stops. Prevent simultaneous spawns on alternate lines.
2. Maintain one stand register for paint, lead-ins, stops, bridges, GSX and `TaxiwayParking`. Record name, number, suffix, index, position, true heading, type, radius and passenger access. Audit stale keys after renumbering.
3. Normalize axes, units and rotation signs. Rotate aircraft-specific datum vectors into stand axes. Use `datum = nosewheel stop − rotated nosewheel vector` and `door = datum + rotated door vector`. Predict World Map spawn independently from the SDK parking reference. Compare wheel positions, door location and height at spawn and taxi-in before tuning GSX.
4. Trace `PARKING` to runways. Check indices, tangency, direction, hold orientation, wing sweep, backtracking and turns. Confirm reachability, remove mandatory hold nodes on a copy and flag bypasses. Separate special and vehicle paths. [Undirected checks in audit_sdk.py](tools.md#sdk-inputs) cannot predict AI, ATC or service routing.

## Jetway integration

Where jetways exist, fit one [stand](models.md#representative-stand). Remeasure each pivot, fixed axis, elevation difference and parked pose. On replacement preserve the accepted world-space interface and arm bearing. Change a shared stand or bridge for an add-on fault only after reproducing it against a passing control.

- Label visual-only models static. Keep fixed connectors clear of moving sections.
- For native bridges verify reach, installed container (e.g. `ASO_Jetway`), pivot, heading, interface and binding. Remove proxies.
- For distinct geometry use the [parametric rig](jetways.md#rig-and-art). Check the [stand fleet](jetways.md#stand-coverage) for every operational bridge, including stock containers. Record unavailable stock limits as unknown.

### Mechanical and service checks

| Symptom | Isolate and verify |
|---|---|
| Missing call or duplicate | Match `Airport/Jetway` to parking by `gateName`, `parkingNumber` and suffix. Check `passengerAccessType`, `SceneryObject/SimObject`, `containerTitle`, instance and availability. Identify each owner, target door and overlapping sweep. Protect nearby bridges. |
| Fold, twin pivots or floating seam | Measure fixed end, pivot, opening and floor in world space. Share an AGL anchor or correct elevations. Deduplicate drums, trims and proxies across LODs. Check reversals and columns in plan, wheels and slope in profile. Measure the actual parked arm. |
| Detached or twisted cabin | Rebuild bind and intermediate world transforms per LOD. A skinned cab retaining a moving parent can receive motion twice when its siblings are rooted. Compare joint indices, inverse binds and baked curves. Prefer one rigid parent per part. Bake art scale into vertices and remeasure the sill. |
| Short reach, collision or floating wheels | Use cabin and canopy offsets, sleeve lengths, minimum engagement, lift, pitch and yaw. XML limits cannot extend sleeves. Sample extension and retraction across parking offsets, yaw, payload and door height. Refine near limits. Flag estimates and unintended collisions. |

Follow the [jetway acceptance gates](verification.md#jetway-acceptance). Check triggers, states, sweeps, LODs, reset and conflicts for other mechanisms in the simulator.

### Add-on aircraft door compatibility

Capture the affected airframe, variant, add-on and GSX versions, gate, spawn or taxi-in method, parked pose and active profile chain. Compare the native main-exit interactive point, visible sill and GSX preferred exit after normalizing datum, axes and units. Read the bridge state and compare its head position to the same door after movement finishes. An SDK attachment status alone cannot establish seal contact. [Flight model configuration](https://docs.flightsimulator.com/msfs2024/retail/content-configuration/cfg-files/flight_model.cfg/) · [SimConnect jetway data](https://docs.flightsimulator.com/msfs2024/retail/programming-apis/simconnect/api-reference/structures-and-enumerations/simconnect_jetway_data/) · [GSX Pro manual](https://www.fsdreamteam.com/gsx_manual_msfs.pdf)

1. For contact aft of L1, log aircraft pose before the call, at lock and after guidance or repositioning. Compare along-body and vertical residuals with exit spacing, stop displacement, head travel and contact-arm error. Check [approach limits](jetways.md#motion-envelope) even when the final pose fits. Small file deltas cannot explain a multi-window miss on their own.
2. Reproduce natively with stairs clear. If necessary compare the affected variant at a stock gate and a known good aircraft here. A failure following one variant warrants checking its live main exit, visible mesh and add-on registration. Private door lists and GSX angles can use other conventions. Keep aircraft files read-only and use supported vendor fixes.
3. Retry via GSX alone at the same pose. Check active airport stop overrides, aircraft profile precedence, preferred passenger door, actual bridge endpoint, `hasjetway`, stairs and bus settings. GSX can reject a distant bridge and dispatch rear stairs. Distinguish that fallback from a wrong native target. For a correct endpoint inspect attach/detach references and moving lane continuity, then observe boarding and deboarding. Record the first failed stage and any competing command. Never force a distance threshold or disable fallback to hide a defect.

## GSX Pro

1. Build from stand records and operations. Respect restrictions on reading or reusing other profiles. Log scenery ID, version and matching mode. ICAO matching can span packages.
2. Distinguish operators, codeshares, handlers and caterers by period. Verify ICAO `airlinecodes`, `handlingtexture`, `cateringtexture` and fallbacks against installed rules. Choose bridge, bus, stairs, walking or disabled per stand. Verify walking routes are documented, continuous and safe.
3. Verify sections, positions and stops by version. Test marshaller sightlines, carts, loaders, trucks and tugs through dispatch, service, withdrawal, bridge retraction and push start.
4. Record permitted directions, line, turn, endpoint and final **nose** heading in true degrees. Try free control points if snapping deviates. Sweep fuselage, tips, tail and tug against neighbors, equipment, bridges, apron limits and shared endpoints. Log minimum clearance, aircraft, location and obstacle. Retest margins within dimension or stop uncertainty.
5. Parse INI strictly. Run [audit_gsx.py](../scripts/audit_gsx.py) with [declared expectations](tools.md#gsx-profiles). Check duplicates, orphan stands, waypoint counts and protected fields. Check sidecar names and Python syntax without execution. Back up profiles, isolate the target and test detection, guidance, service, push, disconnect and heading. Document compatibility, optional install and rollback in [release notes](release.md).
