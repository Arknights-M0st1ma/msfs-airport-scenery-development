# Buildings, equipment and materials

## Representative stand

Before replicating assets across the airport, assemble one terminal bay, a boarding interface, slab joints, paint and representative service equipment at real scale in metres. For a remote stand, use the actual boarding path. Label mock animations as previews and check [operational bindings](operations.md#jetway-integration) separately. For a local fix, reuse the affected area and approved cameras.

1. **Measure independently.** Use registered orthophotos for the plan and front, side and oblique views for heights. Record capture date, scale references, distortion correction, control points and occlusions. Solve one plane at a time. Separate projecting eaves, canopies, corners and recessed glass. Reserve identifiable corners, column feet or mullion intersections as check points. Record pixel errors and metric equivalents where calibrated. Set tolerances from source accuracy and fit requirements. Investigate dates, parallax, units and axes before refining geometry.
2. **Freeze cameras.** Frame the stop bar and facade from the cockpit, equipment silhouettes from a cabin window, joints and supports from below the bridge, and the entrance and signs from landside. Document substitutes where needed. Save position, eye height, orientation, field of view, resolution, crop, exposure, white balance, weather, time and render settings for [repeatable comparisons](verification.md).
3. **Compare before copying.** Review the reference, opaque clay model including windows, shaded render and reimported export in the same view. Unregistered images support qualitative comparisons only. Log evidence ID, camera, discrepancy, cause evidence, change and retest. Check bay spacing, sills, bridge opening, ground contact, material scale and legibility. Resolve shared discrepancies in this sample first.

## Building placement

- Model the actual footprint, roof, curtain walls, canopies, setbacks, connectors and tower relationships. Distinguish wall positions from roof extents. Use floor lines, openings and known dimensions to constrain uncertain heights. Require evidence for features such as a separate tower or viewing deck.
- Anchor each building group to an identifiable feature. Save the local vector from origin to anchor, facade direction and exported axes. Keep glazing, signs and roofing on the same transform. Reconstruct roof outline, door direction, corner elevations and each sill from the SDK placement. Exclude temporary assembly offsets. An extended foundation can hide a seam, but vehicle entrances still need a continuous driving surface.
- Place an asymmetric test object and check front normals, left and right ends, service rooms, signs and parking. Trace the same point through model, projected pavement, separate lights and bridge base. If only one layer diverges, inspect its parent chain, axis convention and any second rotation.
- Prioritize reveals, corner trims, drains, floor edges and light recesses visible from outside. Add backing walls, selected furnishings and deliberately dark windows. Preserve local letterforms, sign proportions and line spacing at operating distance. For black glass, inspect normals, transparent sorting, coincident panes, interior light and environment before changing reflectivity. Test thin double-sided sheets separately from glass solids.

## Material production

1. **Source rights.** Use photo pixels only where modification and redistribution as textures are permitted. Correct lens distortion, rectify a single plane with at least four well-spread control points and measure error on extra points. Mask glare, people, shadows and interiors. Estimate broad illumination in linear space without removing real color bands. Keep highlights and reflections out of base color.
2. **Original reconstruction.** For reference-only imagery, derive dimensions, panel rhythm, joint spacing, drainage and color range. Separate broad variation, seams and near-field grain. Place dust on ledges, streaks along drainage paths and corrosion on exposed metal. Respect recent repairs and save procedural seeds.
3. **Texel density.** Divide occupied pixels on each UV axis by physical length before baking. Check unintended overlaps, projection cage, edge dilation, atlas gutters, mip bleed and compression. Replace only the undersampled region, matching texture phase at seams. Avoid stacked full surfaces.
4. **Export.** Under the usual glTF convention, decode base color and emissive RGB as sRGB. Treat normals and physical properties as linear data. Check the exporter and material before assuming COMP uses R for occlusion, G for roughness and B for metallic. Test a known raised feature against the target SDK and offline viewer for tangent errors, mirrored UVs and double inversion of the normal green channel.
5. **Read back.** Compare bitmap descriptors, texture slots, alpha retention, MASK cutoffs and compiled KTX2 mip levels. Generic viewers may ignore simulator extensions. Compare the same pane, wheel hub and slab joint under sun, overcast, grazing light and wet conditions.

| Material | Acceptance |
|---|---|
| Glass | Pane width and frame depth divide reflections. Check parallax between backing, glass and frame. Avoid baked skies or permanent lighting. |
| Painted metal | Separate coating response from exposed metal. Model silhouette folds, bake small rivets and verify a moving highlight crosses curves continuously. |
| Concrete and asphalt | Match slab, seal, paving strip, aggregate and brush scales. Follow actual wheel tracks and maintenance patterns. Leave snow and surface water dynamic. |
| Paint | Keep measured strokes legible after wear, roughness and mip generation. Check [projected markings and crossings](surfaces.md) at oblique angles. |

## Secondary assets and cost

- Check hangar, fire station, service and school building volumes, openings, foundations and aircraft clearance before detailing. For static aircraft, verify resident or visiting status, variant, livery and registration in the same period. Review fuselage sections, wing roots, tail, landing gear and propeller or rotor clearance. Keep operational stands available and test traffic conflicts.
- Match ground service equipment wheelbase, track, cab rake, couplings and working mechanisms. For buses and cars, check roof, windshield, arch and bumper profiles in front, side and oblique clay views. Rebuild incorrect sections. Preserve structural creases and apply local bevels or weighted normals only where justified. Separate paint, rubber, hubs, lenses and glass. Spend detail on equipment visible during pushback before distant vehicles.
- Drive stalls and vehicles from the same parking grid. Include mirrors, turning envelopes, access lanes, fire doors, boarding routes and bridge travel. Place people and baggage by activity and sightline. Check native spawns, AI and add-on vehicles.
- Reuse meshes and materials. Batch by visibility and location so large bounds do not prevent culling. Keep silhouettes and joints up close, merge small components at intermediate levels and retain color, glazing, wheels and essential lights at distance. Check pivots, animation parents, bounds and lights across levels.
- Per level, record triangles, material primitives, instances, distinct textures, alpha coverage and residency assumptions. Sum block count times bytes per block for each mip and count shared resources once. A full 2D mip chain costs roughly `width × height × effective bits per pixel ÷ 8 × 4/3` bytes for similarly sized dimensions. Disk size cannot predict residency. Compare main-thread and GPU frame times and VRAM at fixed aircraft, view distance, weather, resolution, cache state and frame generation.

## LOD diagnostics

1. For a white or popping asset, trace the model XML to the active mesh at each level. Force each level and compare screen-size thresholds, triangle counts, material assignments, base color factors and textures. A previously approved near mesh may serve as a middle level. Delaying every switch increases load.
2. Run [audit_uv.py](../scripts/audit_uv.py) as described in the [tool guide](tools.md). Inspect the indexed triangles and actual UV set of each textured primitive. Separate missing data, repeated points and zero-area mappings by affected surface area. Distinguish deliberate atlas point samples and tiny quantized triangles from a collapsed body panel. Check distant sampling against white borders and neighboring tiles.
3. Where permitted, compare your export and compiled texture bindings, UVs and mip levels. Use [Debug LODs](sources.md) in the simulator, varying distance and object detail separately along the same sightline. Separate transitions from streaming delay, exposure and material faults. Screen coverage depends on field of view, so avoid promising a fixed switch distance.
