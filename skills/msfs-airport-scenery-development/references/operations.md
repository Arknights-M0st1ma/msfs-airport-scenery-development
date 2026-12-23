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

Where jetways exist, fit one [stand](models.md#representative-stand). Remeasure each pivot, fixed axis, elevation difference and parked pose.

- Label visual-only models static. Keep fixed connectors clear of moving sections.
- For native bridges verify reach, installed container (e.g. `ASO_Jetway`), pivot, heading, interface and binding. Remove proxies.
- For distinct geometry build and runtime-test authorized custom SimObject models, configuration, behaviors, LODs, IK and service binding together.

### Custom motion and hood

1. When adapting a working rig, preserve the fixed interface and parked arm in world space. Derive placement heading from the new local axis. Keep the stand, stop and aircraft data fixed as controls. Verify the intended bindings in the package and check an untouched stand.
2. Trace the main chain through the telescoping sleeve to the head. Level the cabin against tunnel slope and swivel it independently. Match the secondary contact point to the visible sill edge. Put wheel lift on the ground lock and keep ground supports clear of cabin rotation. Check wheel radius, roll and steering. Follow passenger graph nodes through their moving parents at each LOD.
3. For the six-channel Asobo hood, map each side's bend and deployment plus top horizontal and vertical motion from the selected exit to the installed templates and glTF tracks. Respect percentages, deployment angles, signed top offsets and rates. Compare targets, interpolation, times and values across source and compiled LODs. Replay asymmetric inputs through deploy, hold and release. Check pad continuity, travel and return to rest. Verify actual fuselage contact and door clearance in the simulator.

### Reach across aircraft types

1. Fit each stand's rig to the range of door positions. Group variants only after comparing datum, nose gear, usable passenger exit, sill height, door normal and hood inputs. Keep flyable configurations, references, AI proxies and generic door samples separate. Record missing exits and exclusions. Wingspan alone cannot establish access, especially with integral stairs or nearby propellers.
2. Solve [spawn and nosewheel alignment](#stand-and-route-geometry) separately. Start with the native exit. Vary GSX nose and door offsets independently as sensitivity checks. For a level arm aligned with the door normal, use `head = door + outward unit normal × (arm length + approach gap)`. Reduce the gap to zero. Vary parking offsets, yaw, sill height and normal. Replay stow, approach, contact and return at rig rates on each LOD.
3. Report extension and retraction margins, minimum sleeve overlap, joint limits and overshoot past the door plane. Check trim through the sleeve mouth and inner-end clearance at full compression. Consider unequal tube lengths if one stand needs a wider range. Sample tire edges and stair feet against local grade. Sweep the full width against adjacent bridges, obstacles and staged equipment. Separate failed targets and skipped replays from completed paths.

### Mechanical and service checks

| Symptom | Isolate and verify |
|---|---|
| Missing call or duplicate | Match `Airport/Jetway` to parking by `gateName`, `parkingNumber` and suffix. Check `passengerAccessType`, `SceneryObject/SimObject`, `containerTitle`, instance and availability. Identify each owner, target door and overlapping sweep. Protect nearby bridges. |
| Fold, twin pivots or floating seam | Measure fixed end, pivot, opening and floor in world space. Share an AGL anchor or correct elevations. Deduplicate drums, trims and proxies across LODs. Check reversals and columns in plan, wheels and slope in profile. Measure the actual parked arm. |
| Detached or jumping cabin | Check `IK_MainHandle`, `IK_SecondaryHandle` and `IK_WheelsGroundLock`. Rebuild bind and intermediate world poses per LOD. Compare source and export parents, joint indices, inverse bind matrices, axes and baked curves. Check double transforms. |
| Short reach, collision or floating wheels | Use cabin and canopy offsets, sleeve lengths, minimum engagement, lift, pitch and yaw. XML limits cannot extend sleeves. Sample extension and retraction across parking offsets, yaw, payload and door height. Refine near limits. Flag estimates and unintended collisions. |

Isolate bridges and stairs. Test cold spawn, taxi-in, call, seal, retract, reconnect and reload per stand. Capture nose, stop, pivot and fixed interface in plan and profile. Retest with GSX separately. Check triggers, states, sweeps, LODs, reset and conflicts for other mechanisms in the simulator.

## GSX Pro

1. Build from stand records and operations. Respect restrictions on reading or reusing other profiles. Log scenery ID, version and matching mode. ICAO matching can span packages.
2. Distinguish operators, codeshares, handlers and caterers by period. Verify ICAO `airlinecodes`, `handlingtexture`, `cateringtexture` and fallbacks against installed rules. Choose bridge, bus, stairs, walking or disabled per stand. Verify walking routes are documented, continuous and safe.
3. Verify sections, positions and stops by version. Test marshaller sightlines, carts, loaders, trucks and tugs through dispatch, service, withdrawal, bridge retraction and push start.
4. Record permitted directions, line, turn, endpoint and final **nose** heading in true degrees. Try free control points if snapping deviates. Sweep fuselage, tips, tail and tug against neighbors, equipment, bridges, apron limits and shared endpoints. Log minimum clearance, aircraft, location and obstacle. Retest margins within dimension or stop uncertainty.
5. Parse INI strictly. Run [audit_gsx.py](../scripts/audit_gsx.py) with [declared expectations](tools.md#gsx-profiles). Check duplicates, orphan stands, waypoint counts and protected fields. Check sidecar names and Python syntax without execution. Back up profiles, isolate the target and test detection, guidance, service, push, disconnect and heading. Document compatibility, optional install and rollback in [release notes](release.md).
