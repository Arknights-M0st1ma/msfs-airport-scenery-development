# Airfield lights and night scenes

## Assign each system an owner

Use the [survey frame](survey.md). Per direction record evidence, extent, color, spacing, intensity, schedule, outages and native or custom control. Preserve working systems when uncertain. A dark photo cannot confirm absence.

| System if present | Check |
|---|---|
| Runway | Locate edge, centerline, threshold, end, touchdown zone, turn pad and guidance lights along one axis. Check remaining-distance colors and both faces of shared fixtures. |
| Taxi | Follow centerline tangents through bends and branches. Deduplicate junctions. Check holds, stop bars and edge coverage (often omnidirectional). Trace outages by segment beyond network flags. |
| Approach | Verify type, length, side rows, crossbars and flasher sequence per end. |
| Other aids | Check PAPI side, station, height, slope and live indications. Verify beacon, windsock, obstruction and weather lights separately. |

Check `LightPreset`, `EdgeLights`, `LightSupport`, `Vasi` and `ApproachLights` against [target SDK samples](sources.md). Test replacements in isolation before disabling native lights. Test switching, dimming and visibility response. Emissive housings alone cannot provide guidance.

## Align lights, supports and terrain

1. Record threshold, profile and terrain revision. Map each instance to end, station, signed offset, optical center, datum, support, preset and LODs. Distinguish predicted stock rows from observations. Check duplicates, coverage and exclusions.
2. Verify direction, horizontal and vertical sectors, masks, color, daylight boost, steady and flashing positions and timing. Check endpoint tangents, bidirectional beams and omnidirectional components individually.
3. Allow insets to follow grade. For fixed assemblies use one datum and `optical height = support elevation at lamp + preset vertical offset`. Subtract transformed local head offset from target to place the origin. Disable ground and slope snapping. Fit legs to ground. Separate lens depth offsets from height errors.
4. Compare exported heads, crossbars and feet in world space at each LOD against independent light records. Vary assumed ground height while holding optical planes fixed to expose AGL drift. Trace near, middle and far approach sightlines past lenses, supports, terrain and canopy. Record clearance and unknowns.
5. After grading, recheck burial, threshold plane and sightlines. Refit inset and elevated systems separately. Move plane, heads, crossbars and sources together across LODs. Refit legs to ground and verify neighboring rows, runways and navigation.

## Aim floodlights and light buildings

- Calibrate one exported beam on a landmark. Check parents, forward axis, angular units, XML vector order and separators against compiled and DevMode directions.
- Read optical center `P`, unit direction `D` and cone angle. For `y = H` and `Dy ≠ 0`, intersect at `P + tD` where `t = (H − Py) / Dy` and `t > 0`. Iterate on slopes. Check near, middle and far work areas and spill.
- Plot native lights, custom lights and supports separately. Sample a common plane with cone half-angle, incidence cosine, attenuation and occlusion. Report relative intensity, orientation, scale, normalization and omissions unless calibrated.
- Tune emission, illumination and glass transmission by room use. Preserve unlit areas at fixed exposure.

## Reproduce missing or excessive light

- Follow [simulator and flight checks](verification.md#simulator-and-flight-checks). Match aircraft, exterior lights, exposure, weather and time. Compare stock and candidate on each final and in both taxi directions at holds, connectors and stands. Check dusk, night, rain, fog and local snow for bleed, floating lights, dark patches, glare and wet reflections.
- Check active XML, load order, time, sector, offset, occlusion and preview markers. Toggle native lights, housings, projections, terrain and supplementary rows separately. Isolate daylight boost for glare and retest daytime fog.
- For one gap, verify spacing and intentional junction openings. If a compiled single-vertex row stays invisible in sector, isolate a two-vertex directional row with a local exclusion at the helper point. Verify hardware, neighbors and reverse view for extras. Limit conclusions to that setup.
