# Buildings, equipment and materials

## Representative stand

Model one relevant area in metres before copying. Include boarding, bay, pavement, paint and equipment as applicable. For repairs use the affected area. Distinguish previews from [service bindings](operations.md#jetway-integration).

1. Fit the footprint from registered imagery and heights from front, side and oblique views. Log date, scale, distortion correction, controls and occlusions. Solve one plane at a time. Measure errors on withheld points in pixels and, if calibrated, metres. Set tolerances from source accuracy and fit. Resolve date, parallax, unit and axis conflicts.
2. Save applicable cockpit, cabin, ground and landside [views](verification.md). Match pose, field of view, crop, resolution, exposure, white balance, time, weather and renderer.
3. Compare reference, opaque clay including glazing, shaded render and reimport. Use unregistered views qualitatively. Log source, view, discrepancy, cause, fix and retest. Resolve bay spacing, sill, opening, contact, scale and legibility errors.

## Building placement

- Separate footprints from overhangs. Verify setbacks, connectors and towers. Constrain heights with floors and openings.
- Save origin-to-anchor vector, facade direction and export axes. Share transforms across signs, glass and roof. Rebuild outline, door direction and sill heights from final placement. Keep entrances drivable across foundation extensions.
- Trace one asymmetric landmark through mesh, pavement, lights and bridge base. Check front normals and handedness. For mismatches inspect parents, axes and repeated rotations.
- Prioritize visible reveals, trims, drains, floor edges, light recesses, interior backing and local lettering. Check sign proportions and spacing at operating distance. For black glass inspect normals, sorting, coincident panes, interior and environment lighting before reflectivity. Test double-sided sheets separately from solids.

## Material production

1. Require modification and redistribution rights for photo textures. Correct distortion, rectify each plane with ≥4 well-spaced controls and test extra points. Mask people, glare, shadows and interiors. Remove broad illumination in linear space while preserving real color bands.
2. Reconstruct dimensions, panel rhythm, joints and colors from reference-only sources. Separate broad variation, seams and grain. Follow ledges, runoff, exposed metal and repair dates for weathering. Save seeds.
3. Compute `texels/m = occupied pixels / metres` per UV axis. Check overlaps, bake cage, dilation, gutters, compression and mip bleed. Replace undersampled patches in phase without stacking surfaces.
4. For glTF decode base color and emissive RGB as sRGB, normals and physical data as linear. Confirm COMP channels (typically R occlusion, G roughness, B metallic). Test a raised detail for tangents, mirrored UVs and double green-channel inversion in exporter, viewer and target SDK.
5. Compare descriptors, slots, alpha, MASK cutoff and compiled KTX2 mips where used. Viewers may ignore extensions. Check sun, overcast, grazing light and rain.

| Material | Inspect |
|---|---|
| Glass | Frame depth, pane width, reflection breaks and backing parallax. Avoid baked skies and highlights. |
| Metal | Coating versus exposed substrate, folded silhouette and continuous moving highlights. Bake small rivets. |
| Pavement | Slabs, seals, paving strips, aggregate, brush scale and wear. Keep water and snow dynamic. |
| Paint | Check [projected strokes](surfaces.md) obliquely after wear, roughness and mip generation. |

## Secondary assets and cost

- Check outbuilding volumes, openings, foundations and aircraft clearance. Match static aircraft to period, visit, variant, livery and registration. Inspect fuselage sections, wing roots, tail, gear and propeller or rotor clearance. Protect live stands.
- Match vehicle wheelbase, track, cab, arches, bumpers, couplings and mechanisms in multiple clay views. Correct profiles before bevels or weighted normals. Preserve creases and separate rubber, hubs, lenses, paint and glazing. Prioritize pushback views.
- Share parking grids. Allow for mirrors, turns, lanes, fire doors, boarding, bridge sweeps and native or add-on traffic. Place people and bags by activity and sightline.
- Reuse resources and batch locally for culling. Merge small parts progressively. Preserve silhouette, color, glazing, wheels and required lights. Check bounds, pivots and animation parents per LOD.
- Record triangles, primitives, instances, textures, alpha coverage and residency assumptions per level. Sum `blocks × bytes/block` per mip, counting shared resources once. For near-square textures estimate a full mip chain as `width × height × effective bits/pixel ÷ 8 × 4/3` bytes. Measure VRAM and main-thread/GPU times under matched views, aircraft, weather, resolution, cache and frame generation.

## LOD diagnostics

1. For white or popping assets, trace model XML or equivalent. Force each LOD and compare screen-size thresholds, triangles, material assignments, base color factors and textures. Consider the near mesh at midrange before delaying all switches.
2. Run [audit_uv.py](../scripts/audit_uv.py) per [tool guide](tools.md#lod-and-uv-checks). Inspect indexed triangles in each primitive’s active UV set. Rank missing, repeated and zero-area mappings by surface area. Separate intentional point samples and quantization from collapsed panels. Check white borders and atlas bleed.
3. Compare authorized compiled bindings, UVs and mips with export. In [Debug LODs](sources.md) vary distance and object detail independently along one sightline. Isolate streaming, exposure and material faults. Switch distance varies with field of view.
