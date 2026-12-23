# Pavement, markings and scenery boundaries

## Design one pavement sample

1. Pick a [stand](models.md#representative-stand) or movement area. Use [cleared observations](survey.md#rights-before-use) and applicable local markings standards. Check construction phases from above, joints and tracks from the cockpit, aggregate, normals and paint edges up close.
2. Derive wear from wheel paths. Main wheels cut inside nosewheel turns. Trace trailers and bridge wheels separately. Place stains at service points and wear at stops. Follow drainage, traffic and repairs. Avoid blanket darkening and baked old paint.
3. Cut out or blend replacements. Match color, joints, normal and roughness distributions and UV phase. Derive repeats from both physical spans independent of resolution. Leave mip gutters.
4. Assign surfaces, projections, paint, text and paths separately. Verify [SDK behavior](sources.md). For terrain-baked projections check base and detail slots, LOD, rain and packed channels (typically G roughness only, ignoring metallic and AO). For `ASOBO_material_detail_map` check declaration, `detailColorTexture`, `detailNormalTexture`, `detailMetalRoughAOTexture` and scalar `UVScale`.
5. Check taxi joints, runway grooves, touchdown rubber, repairs, widths, thresholds and turn pads against current charts and imagery.

## Runway entries and holding positions

Per junction log crop ID, resolution, date, cockpit direction, effective chart, available views of both sides and uncertainties.

- Check color, width and local glyphs separately for designators, thresholds, aiming points, touchdown zones, centerline and edges. Cross-check construction records. Avoid extrapolating from one sample.
- Distinguish pavement edge, stripe center, paint extent, shoulder and light row. Record breaks on both sides, including restricted connectors. Fit arc endpoints to imagery and branches to main-curve tangents. Log residuals. Keep functional paths continuous under number gaps.
- Sample final polygons across entry start, middle and end, more densely on bends. Check slivers, surviving width, twin stripe spacing and intersections. Compare paths, paint, lights and clearance at common stations. For visible seams check shared projection origin, rotation and boundary vertices.
- Check each hold from entry and exit for designator count and order, solid and dashed sides, text, signs, lights, nodes and seasonal legibility.
- Estimate `stripe texels = width (m) × local texels/m ÷ 2^mip_level`. Check oblique legibility after projection and rebaking using the [preview rules](models.md#blender-previews). Isolate base and paint color, normals and roughness. Preserve unique numbers, edges and repairs when deduplicating.

## Exclusion tests

Map old anchors and bounds. Log source, scope, rollback and neighbors to protect. Check SDK priorities. Rectangles affect only declared categories. Isolate airport records, scenery, traffic, vegetation, windsocks, lights and runtime injections.

| Symptom | Isolate and retest |
|---|---|
| Missing or ghosted paint | Compare stock, surfaces alone, network alone and combined. Check textures, UVs, transparency, automatic centerlines after network changes and baked duplicates. Assign one owner per marking. Verify Airport nesting, `drawOrder`, `priority` and `groundMerging`. |
| Diagonal stripes or broken paving | Toggle procedural parking, projections, terrain and vehicles. Check UV seams and priority ties. Subdivide across grade changes, share boundary samples and narrow exclusions. Retest near, far, backlit and after reload. |
| Duplicate structures or road lights | Separate library objects, generated buildings, roads, airport definitions and packages. Target rectangles, polygons or airport layers by type. Recheck facility list, neighbors and jetway bindings independently. |
| Grass on pavement | Isolate cards, surface coverage and native vegetation. Mask shoulders, fillets, service roads and lights. Test transformed blades and triangles at every LOD for edge crossings and containment. Origins miss overhangs. |

Inventory sign panels and shared light rows before removal. Verify surviving beacons, ILS, frequencies, procedures, starts, stands and adjacent scenery against [operational ownership](operations.md).

## Edge transitions

Match observed pavement, soil, gravel and turf bands to drainage, mowing and maintenance. Add documented grates and sparse planting clear of movement and sightlines. Favor seasonal vegetation and fade distant alpha cards. Inspect seams before blending.

Trace the terminal frontage to access roads, parking, service gates and nearby land use. Check local traffic side, lane continuity, fencing, utilities, setbacks, road grades and native traffic conflicts. Match regional vegetation, density and seasonal cover. Inspect skyline and ground transitions from approach and street level. Recheck culling cost before extending the modeled area.
