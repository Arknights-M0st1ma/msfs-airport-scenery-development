# Pavement, markings and scenery boundaries

## Design one pavement sample

1. Use the [representative stand](models.md#representative-stand). Inspect slab layout and color unobstructed, then restore aircraft and equipment. Separate construction phases visible from the air, joints and tracks at medium range, aggregate and pores up close, and micro-normal and paint edges.
2. Use one metric path and wheel geometry to place wear. The nosewheel follows the guide while main wheels cut inside bends. Trace trailers and bridge wheels separately. Concentrate wear at stops and fluid staining in plausible service areas. Follow drainage and slope for wetness. Respect traffic and repair dates. Avoid broad dark overlays or baking old paint into the base.
3. Cut out the replaced region or blend within one material. Match color, joint positions, normal and roughness distributions and UV phase across boundaries. Derive repeat counts from both physical spans so changing resolution preserves scale. Leave atlas gutters for distant mips.
4. Assign native surfaces, projected meshes, paint, native text and operational paths explicitly. Check the target [SDK documentation](sources.md). For terrain-baked projected meshes, verify base and detail color, normal and packed textures. The projection uses G roughness and ignores metallic and AO. Check texture slots, terrain LOD and actual rain response. When using `ASOBO_material_detail_map`, check the extension declaration, `detailColorTexture`, `detailNormalTexture`, `detailMetalRoughAOTexture` and scalar `UVScale`.
5. Review from the nose, below the bridge, above the aircraft side and at distance before replicating. Tailor taxiway joints, runway grooves, touchdown rubber and repairs separately. Use current charts and imagery to check widths, spacing, edges, thresholds and turning pads.

## Runway entries and holding positions

Keep a record per junction with orthophoto crop ID, ground resolution, date, cockpit approach direction, effective chart and photographs of both sides where available. Mark unresolved details explicitly.

- **Paint and glyphs.** Some Japanese airports in snowy regions use yellow runway paint. Verify designators, threshold bars, aiming points, touchdown zones, centerline and edges separately. Compare construction records where available. A chart legend, one winter screenshot or one measured contract item cannot establish airport-wide color or width. Preserve distinctive and local-language glyphs.
- **Boundary geometry.** Distinguish pavement edge, stripe center, full paint extent, shoulder and light row. Record breaks or continuous lines on each side, including restricted connectors and the opposite edge with no entry. Fit arc endpoints to imagery. Constrain branch endpoints and tangents to the main curve. Record residuals. Keep the functional path continuous beneath any gaps for stand numbers.
- **Full-width cuts.** Sample the final paint polygons across the entry start, midpoint and end, increasing density on bends. Inspect for unintended slivers inside the opening and verify surviving width beside it. Measure twin stripe spacing and intersections separately. Compare network points, painted area, lights and clearances at shared stations. If aligned world vertices still show a seam, test a common projection origin, rotation and boundary vertices.
- **Holding direction.** From the runway entry viewpoint, verify single or paired designators, order, solid and dashed sides, surface text, adjacent signs, lights and holding nodes. Confirm each end or intermediate intersection independently. An illustration for one hold cannot specify every location. Inspect both entry and exit views and legibility under snow.
- **Visibility.** Estimate texels across a stripe as `width in metres × local texels per metre ÷ 2^mip_level`. Test oblique views after terrain projection and rebaking. Isolate base and paint color, normals and roughness. Check for unique numbering, edges or repair detail before removing duplicate channels.

## Exclusion tests

Identify each source separately. A rectangle affects only its declared categories. Test airport records, library objects, generated buildings, roads, vehicles, vegetation, light rows, windsocks and runtime injections. Map the old anchor and bounds, including objects offset from their proposed replacements. Record scope, provenance, rollback and adjacent objects expected to survive. Check available categories and priority behavior for the target SDK version.

| Symptom | Isolate | Correct and retest |
|---|---|---|
| Missing or ghosted paint | Compare stock, surfaces only, network only and combined variants. Inspect loaded textures, UVs, projection ownership, automatic markings and transparent runway settings. | Assign a single drawing source per marking. Check whether replacing the network disables automatic centerlines. Place layers requiring airport ordering under the correct Airport and review `drawOrder`, `priority` and `groundMerging` together. Inspect the base for baked duplicates. |
| Diagonal parking stripes or broken tactile paving | Separate procedural parking, projections, terrain and custom vehicles. Check large triangles crossing slopes, UV seams and equal-priority overlaps. | Subdivide where slope changes, share boundary samples and constrain the exclusion. Recheck near, far, after reload and against the light. |
| Duplicate towers, interpenetrating bridges or streetlights over vehicles | Distinguish library objects, generic or detected buildings, road lighting, airport definitions and other packages. | Use targeted rectangles, polygons or airport-layer changes by type. Verify the facility list and nearby survivors. Excluding a building leaves its jetway binding to be checked separately. |
| Grass on a hard shoulder | Toggle custom grass cards, surface coverage and native vegetation independently. | Create clearance masks from actual shoulders, turn fillets, service roads and light positions. Intersect transformed blades and triangles at every LOD against these masks. Include edge crossings and complete containment. An instance origin alone misses overhangs. |

Before removing signs, inventory direction panels. Before replacing apron lights, trace shared rows. Verify retained beacons, ILS, frequencies, procedures, starts and other stands, including objects beyond the work boundary. See [operational ownership](operations.md).

## Edge transitions

Use observed bands of concrete, asphalt, bare soil, gravel, turf and shrubs. Vary widths with drainage, mowing and maintenance. Add documented grates and sparse clusters, keeping sightlines and movement areas clear. Favor native seasonal vegetation where suitable and fade distant alpha cards. Inspect the actual boundary rather than hiding seams with uniform blur.
