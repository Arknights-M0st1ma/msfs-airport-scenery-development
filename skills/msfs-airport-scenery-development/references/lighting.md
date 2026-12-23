# Airfield lights and night scenes

Use this guide after [axis and terrain checks](survey.md), or to reproduce a reported lighting fault.

## Assign each system an owner

For each direction, record evidence, presence, color, orientation, intensity class, spacing, extent, operating schedule, outages, stock controls, custom light points and visible hardware. Preserve working facilities when evidence is incomplete. A dark photograph alone cannot establish absence. Keep operational indications accurate.

| System | Verify independently |
|---|---|
| Runway | Edge, centerline, threshold, end, touchdown zone, turn pad and guidance lights. Calculate stations from the common axis. Check remaining-distance color changes, shared bidirectional fixtures and visible sides at both ends. |
| Taxiway | Centerline, edge, bends, branches, holds and stop bars. Derive turns from the common path and deduplicate branch starts. Stock network flags can omit independent scenery lights. Investigate partial outages by segment. |
| Approach | Determine system type, extent, crossbars, sequenced flashers, side rows and orientation for each end. Do not assume symmetry. |
| Visual aids | Verify PAPI side, longitudinal position, slope, elevation and actual indication. A housing alone cannot provide slope guidance. Check beacons, windsocks, obstruction and weather-related lights separately. |

Preserve correct native operation. For documented gaps, isolate stock controls or custom rows in a test variant. Check `LightPreset`, `EdgeLights`, `LightSupport`, `Vasi` and `ApproachLights` against [version-matched SDK examples](sources.md). Before disabling automatic lights, test their replacement. Emissive materials and custom rows may lack native switching, visibility response or dimming.

## Align lights, supports and terrain

1. **Freeze the frame.** Record threshold controls, runway profile and terrain revision. For each fixture record end, station, signed offset, type, target optical center and datum, direction, preset, support surface, instance and LODs. Distinguish predicted stock positions from observations. Check for duplicate automatic and custom rows.
2. **Set optical behavior by function.** Blue taxiway edge lights may use omnidirectional horizontal coverage. Taxiway centerline lights typically follow a path or branch. Verify runway bidirectional beams, threshold, end and approach directions, masks and colors separately. Confirm shared fixtures and omnidirectional components from evidence. For custom rows check endpoint tangents, corners, horizontal and vertical sectors, daylight boost, steady and flashing positions and sequence timing. A generic point source cannot reproduce a directional aviation beam.
3. **Choose the height reference.** Inset fixtures can follow terrain. For elevated lights on fixed supports, compute target optical height from `LightSupport` elevation at the lamp plus preset vertical offset in the same datum. Place the model origin on the head plane or subtract the transformed local head offset from the target. Disable ground and slope snapping for fixed-height assemblies. Fit each leg to the ground. Track intentional depth offsets between lens, steady and flashing lights separately from vertical error.
4. **Test independently.** Read head, crossbar and foot positions from exported geometry and placement matrices at every LOD. Compare to independent light records. Check support coverage, overlaps and exclusions. Vary assumed ground height while holding fixed optical planes constant. Using one DEM to derive both predictions hides drift between AGL and fixed heights. From near, middle and far approach eye points, trace visibility to each light. Record lens, front-row support, terrain and canopy clearance and unknowns.
5. **Reopen after grading.** Check head clearance against the new threshold plane, local ground and longitudinal sight lines. A housing can align perfectly with a buried light. Refit ground and elevated systems separately. If a row must move, update plane, heads, crossbars, steady and flashing sources together, keep legs grounded and synchronize all LODs. Verify unchanged runway records, navigation and adjacent rows.

## Aim floodlights and light buildings

- Target near, middle and far work areas from actual high-mast, entrance and road fixtures. Read back optical center `P`, unit direction `D` and cone angle. For a horizontal plane `y = H` use `t = (H - Py) / Dy` when `Dy` is nonzero. A forward intersection needs `t > 0` and lies at `P + tD`. Iterate against sloped ground. Identify beams aimed at roofs, sky or grass.
- Check one known landmark with one directional light. Exporters, previews and simulator extensions may disagree on forward axes. Verify parent transforms, angular units, XML vector order and separators, compiled output and DevMode directions before changing any axis convention.
- Plot stock references, custom rows and physical supports separately. Sample one plane using cone half-angle, incidence cosine, distance attenuation and documented occlusion assumptions. State normalization, scale, orientation and omissions. Label results as relative intensity unless measured illuminance is available.
- Separate public areas, offices, unlit windows and plant rooms. Tune emission, illumination and glass transmission independently. Retain dark surroundings and avoid compensating for gaps with global exposure.

## Reproduce missing or excessive light

1. Lock aircraft, exterior lights, time, visibility, exposure and graphics. Record affected procedure and segment with stock alone and the candidate enabled.
2. Check absence, replacement, occlusion, offset, viewing sector, time control and preview-only markers. Inspect active build input, airport XML, load order and direction. Toggle native lighting, housings, projections, terrain and supplementary lights one at a time.
3. Follow the [simulator and flight checks](verification.md#simulator-and-flight-checks). Capture both finals, thresholds, taxi directions, holds, connectors and stands at dusk, night, in rain, fog and representative local snow. Look for color bleed, floating points, height changes, dark patches, hot spots and mirror-like wet pavement.
4. For one missing light, establish expected spacing and check for an intentional opening at a junction or turn pad. If a compiled single-vertex custom row remains invisible in its intended sector, compare an isolated two-vertex directional row with a local exclusion at the helper point. Confirm no extra light or hardware, and check neighbors and reverse visibility. This experiment cannot establish universal single-point behavior.
5. For daylight glare, isolate daylight boost. Recheck daytime fog visibility after any adjustment.
