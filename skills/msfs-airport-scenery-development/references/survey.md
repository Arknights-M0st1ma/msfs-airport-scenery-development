# Survey control

Set the [project](../assets/project.json) epoch, variant, scope and budgets. Include visible approaches and drainage. Separate construction phases.

- **New** — Verify absence, identifier, location and status against the World Map, facilities, navaids and add-ons. Never borrow an identifier.
- **Enhancement** — Compare fixed stock views and facility readback. Assign [ownership](../assets/ownership.csv) per layer. Keep working stock functions.
- **Port** — Preserve the source. Confirm contributor and dependency rights. Check units, axes, instances, negative scale, material channels, emission, animation and GUIDs. Replace unavailable assets independently.

## Reuse local evidence

1. Name the decision, feature, target date, required precision and intended use. Search the project's [evidence.csv](../assets/evidence.csv) with [`audit_evidence.py --find`](tools.md#project-setup-and-sources). Check linked records and unindexed local files before requesting sources.
2. Read the relevant page, view or video interval. Check airport, coverage, effective dates, renovations, accuracy and rights. A verified hash confirms bytes only. **Stop** when traceable evidence covers the decision within tolerance, material conflicts are resolved and the use is permitted. Reuse its ID.
3. Research only missing, stale, changed or disputed facts. Use codes, historic names and local or English terms. Prefer [authorities](sources.md), operators and designers. Resolve photo conflicts by capture date, lens, viewpoint and temporary works. Estimate dimensions from known spans and record residuals. Flag unseen areas and access limits. If further searches repeat the same evidence, mark uncertainty and continue independent work.
4. Index one claim per stable ID. Record author, URI, page or time range, capture, publication, validity and access dates separately. Note resolution, method, confidence and uncertainty. Cache permitted originals once under `evidence/private/`. Share `local_file` (such as `private/plan.pdf`) and `sha256` across claims. Otherwise keep permitted metadata only. Give revisions new IDs and recheck linked assets.

Review `use_scope` for each destination, including sources and publicity. A purchase or prior approval alone cannot justify redistribution.

| Scope | Action |
|---|---|
| `reference` | Observe or measure where allowed. Exclude images, crops and frames from textures and public repositories. |
| `own` | Review third-party logos, fonts, liveries and identifiable people. |
| `dependency` | Reference permitted IDs. Record version and fallback. Exclude files. |
| `licensed` | Verify owner, terms, permission date, derivatives, redistribution, commercial use and notices. |
| `unknown` | Quarantine and seek an original alternative. |

For current operations revalidate the effective AIP, AIRAC cycle, parking charts, supplements, notices and reopening records. Old photos cannot establish service status. Record each [facility and runway end](../assets/facilities.csv) separately with datum, heading reference, dimensions, displacement, declared distances, lights, spacing, direction and status. Distinguish field and threshold heights, procedures, frequencies and physical antennas. Leave unknowns blank.

## Horizontal control

Apply to georeferenced work. For qualitative previews use relative landmarks and label unmeasured dimensions. Reuse accepted controls when the frame is unchanged.

- Check imagery epoch, orthorectification, pixel spacing, coordinate order and signs. Transform to one CRS. For local east and north in metres and true bearing `A` clockwise from north, `along = E sin A + N cos A`, `right = E cos A - N sin A`. Verify model, vehicle and renderer axes independently.
- Use same-epoch landing thresholds. Check pavement ends, starts and displacements separately. The airport reference point may lie off axis. Reserve three independent non-collinear controls including a lateral feature. Base tolerances on accuracy and clearance.

## Axis residuals

Overlay chart, orthophoto, stock, exported and compiled geometry at thresholds, midfield and extensions. Separate predicted lights from observations. From A to B use stations `0`, `D` and extensions `-d`, `D+d`. Convert inward measurements from B to `D-station` and negate the right offset. Check inward and midpoint true bearings, declination epoch and intentional ILS offsets.

Run `python -B scripts/check_axis.py checks.json` from the skill root. This synthetic UTF-8 example uses WGS84 [latitude, longitude] in degrees.

```json
{
  "thresholds": [[0, 0], [0, 0.01]],
  "tolerance_m": 0.1,
  "points": [
    {"id":"west","group":"axis","lat_lon":[0,-0.002],"right_m":0,"along_m":-222.639},
    {"id":"east","group":"axis","lat_lon":[0,0.011],"right_m":0,"along_m":1224.514},
    {"id":"north","lat_lon":[0.0002,0.005],"right_m":-22.115,"tolerance_m":0.2}
  ]
}
```

- Give unique IDs, measured coordinates and independent `right_m`. Include a known side where `abs(right_m) > tolerance_m`. Optional `along_m` enables planar error. Otherwise compare lateral error. Group edges, paint and lamps by side. Use positive tolerances. Exit 0 passes, 1 exceeds tolerance and 2 rejects input.
- Inspect observed minus expected residuals. Check outliers before interpreting `drift_m_per_km` (null below 1 m span). Test shifts for datum errors, drift for heading or pivot, opposite signs for width or reflection and steps for seams.
- The zero-height WGS84 tangent plane handles the antimeridian. Limit baselines to 1 m–10 km, samples to 10 km from midpoint and absolute latitudes below 85°. Use ellipsoidal geodesics for higher precision. Check height and signals separately.

## Terrain handoff

1. Record DTM or DSM, epoch, native spacing, vertical accuracy, coverage, void codes, rights and resampling. Mask voids before reprojection. Check pixel centres, row direction and shared edges. Interpolation adds no precision. Prefer stock in voids. Where permitted, feather imagery and remove transient objects and duplicate paint separately.
2. For compatible datums, ellipsoidal `h = H + N` uses orthometric height `H` and geoid undulation `N`. Verify signs against controls. Check local height models and SDK AGL/MSL semantics before correcting.
3. Compare stock grading, runway deformation, flattening, rectangle priorities, falloffs, heightmaps, streamed TIN and add-ons. Automatic grading may persist without a profile. Fit runway and taxi grades to controls. Preserve crossfall and drainage. Test equal endpoints and zero deformation only for a justified level core.
4. Cover actual mesh extents including shoulders, turn pads, connectors and roads. Share perimeter nodes and blend to stock. Check dimensions, corner order, units, compiled samples and seam cross-sections. Inspect wheel tracks, foundations and [lamp supports](lighting.md). For runtime discrepancies log package, detail and station. Sample runtime ground heights. Isolate bare terrain from overlays in DevMode.
