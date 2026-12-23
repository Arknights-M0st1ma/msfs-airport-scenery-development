# Survey control

## Rights before use

Check the owner, license and permitted action **before opening, scanning, downloading or importing** any third-party project material. This applies to research, private work, repairs, ports, derived assets and distribution.

- Without explicit authorization, never use another author's airport sources, compiled packages, models, components, vehicles, people, aircraft, textures, PBR maps, UVs, ground art, markings, lights, animations, profiles, GSX files or scripts. Free, paid, public and installed works have the same rule. Decompilation, extraction, conversion, editing, retopology and retexturing cannot supply permission.
- Public screenshots, promotional images and in-simulator views of other scenery may guide quality only. Never sample, trace, reconstruct or aim to replicate the work. Build original geometry and materials from permitted real-site facts. Use SDK-native references only as the SDK and platform allow.
- Link factual observations separately from actual material inputs. Check each contributor, upstream component, generated derivative and intended destination. Preserve terms, grant, date, author, version, restrictions and credit wording. Keep proof private. Pause uncertain uses, substitute original or cleared material, or request a specific grant. Continue independent work.

| Ledger scope | Permitted handling after review |
|---|---|
| `own` | Document creation or complete rights. Check fonts, logos, liveries and likenesses separately. |
| `licensed` | Verify compatible explicit terms including open licenses, public domain or CC0 provenance. Check edits, commercial use, platform, redistribution and notices per use. |
| `reference` | Use real-site observations only as permitted. Exclude source pixels, meshes, crops and frames. |
| `dependency` | Use authorized identifiers only. Record version and fallback. Exclude files. |
| `unknown` | Keep out of production and delivery. Record metadata only. |

Recheck [material IDs and grants](tools.md#project-setup-and-sources) before making derivatives, export, source transfer, runtime packaging and publicity. Review final files, history and obligations independently.

## Reuse local evidence

1. Set decision, date, precision and use. Search the [ledger](../assets/evidence.csv) and permitted caches first. Review only the relevant page, view or interval. A hash verifies bytes. Reuse an ID when the claim is current for the target period, within tolerance, resolved and permitted.
2. For a gap try one targeted [primary source](sources.md) search and a complementary local-language, historical or operator search. Stop sooner when sufficient. Extend only for a distinct lead likely to change the decision. Avoid repeat downloads. Cache permitted originals once under `evidence/private/` with relative `local_file` and SHA-256. Otherwise keep metadata.
3. Resolve conflicts by feature, effective period, authority, precision, viewpoint and construction phase. Separate observed facts, derived measurements and hypotheses. Record one claim per ID with source, author, coverage, method, uncertainty, capture, publication, validity and access dates. Give revisions new IDs.
4. Check current charts, effective publications, supplements, closures and reopenings where applicable. Log [facilities](../assets/facilities.csv) per runway end or stand with heading reference, datum, displacement, distances and status. Separate threshold from field height, antennas from signals. If chart currency, critical facade views or facility configuration remain uncertain, protect known behavior and [bundle questions](workflow.md#resume-and-stop) before dependent changes.

For a new airport verify identity, location and status against authorities, World Map and facilities. Never borrow an identifier. For enhancement assign [ownership](../assets/ownership.csv) and preserve working systems. For authorized ports preserve the source and check units, axes, instances, scale, materials, animations and GUIDs.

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
