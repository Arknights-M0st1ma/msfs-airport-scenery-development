# Airport definitions and services

## Choose the scope of replacement

1. Match simulator and SDK build, nav cycle, stock facilities and add-ons. For permitted SimConnect reads check headers, sizes, indices, counts, units and enums against known landmarks.
2. Prefer working native systems. Test inheritance on a single stand. Check keys, containers and asset groups against [Airport XML](sources.md). Consider fixed connectors to existing bridges where suitable. Avoid reconstructing a network from incomplete summaries.
3. Map each `DeleteAirport` flag to an owner, replacement, rollback and neighboring survivors. Check aprons, projections, paths, paint, jetways, starts, navigation and [object exclusions](surfaces.md#exclusion-tests) separately.

## Runway and navigation checks

- Per end verify [thresholds](survey.md#horizontal-control), true bearing, local designator convention, width, grade, starts, displacement, overrun, declared distances, restrictions, lighting and visual aids. Inspect transparency, automatic markings and route drawing separately.
- Log applicable radio aids by ID, position, elevation, frequency, date and status. Separate visible models, references and signals. GNSS procedures alone imply no ground station. Compare stock and candidate tuning, procedures, LOC and glide indications with matched aircraft and cycle. Verify datums before moving aids.

## Stand and route geometry

1. Reconcile effective charts and push diagrams with measured stops. Rounded coordinates may identify stands without locating stop lines. Prevent simultaneous spawns on alternate lines.
2. Share a stand record across paint, routes, services and `TaxiwayParking`. Include name, number, suffix, index, position, true heading, type, radius and passenger access. Audit stale keys after renumbering.
3. Normalize units, axes and signs. Use `datum = nosewheel stop − rotated gear vector` and `door = datum + rotated door vector`. Compare taxi-in wheel and door positions with independent World Map spawn predictions before tuning services.
4. Trace `PARKING` to runways. Check tangency, direction, hold orientation, wing sweep, turns and backtracking. Separate special and vehicle paths. Test required holds for bypasses. [Undirected connectivity](tools.md#sdk-inputs) cannot predict AI, ATC or service routing.

## Jetway integration

Distinguish static art from callable native or custom containers. Match parking key, suffix and `passengerAccessType` to `Airport/Jetway`, instance and `SceneryObject/SimObject` container title. Remove proxies. Preserve accepted interface and parked arm in world space. Check independent doors and overlapping sweeps for multiple bridges.

Use [stand coverage and rig checks](jetways.md) for operational bridges. Record unavailable stock limits. For other mechanisms check triggers, states, LODs, clearances, reset and conflicts.

## GSX Pro

- Start from verified stands and [cleared inputs](survey.md#rights-before-use). Record matching mode and scenery version. ICAO matches may span packages. Confirm operators, handlers and caterers by period. Verify codes, texture names and fallbacks.
- Choose bridge, bus, stairs, walking or disabled per stand. Check stop reference, walking continuity, marshaller visibility, dispatch, equipment sweep and withdrawal before push.
- Record permitted directions, control points, turn, endpoint and final **nose** heading in true degrees. Try free points if snapping drifts. Sweep fuselage, tips, tail and tug past neighbors, structures and shared endpoints. Log limiting clearance, obstacle and aircraft. Retest margins within uncertainty.
- Run the [INI check](tools.md#gsx-profiles). Inspect sidecar names and syntax without executing profile code. Back up permitted profiles, isolate the target and test detection, guidance, service, push, disconnect and heading. Document optional installation and rollback.
