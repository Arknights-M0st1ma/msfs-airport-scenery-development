# Scope, evidence and survey control

Use this guide before placing assets, changing a runway or accepting terrain. Keep coordinates and tolerances specific to the project. These checks support simulation scenery only.

## Choose the project mode

| Mode | First checks | Decision |
|---|---|---|
| New | Stock World Map, facility list, nearby navigation aids and installed add-ons | Confirm the airport is missing. Verify its identifier, position and status. Never borrow a nearby identifier. |
| Enhance | Stock views at fixed cameras, stand list, facility readback, add-ons and issue history | Keep, supplement, replace or defer each layer in the [ownership ledger](../assets/ownership.csv). An appearance update can leave airport data intact. |
| Authorized port | Editable source, rights holder, platforms, modification and redistribution terms, contributors and dependencies | Convert only authorized layers. Check units, axes, instances, negative scale, material channels, emission, animation and GUIDs against a preserved branch. Create independent replacements for unavailable assets. Never extract protected products without permission. |

For a new workspace, follow the [initialization instructions](tools.md). Set scope, epoch, baseline, control points and budgets in [project.json](../assets/project.json). Keep private references in `evidence/private`, editable work in `source`, reproducible inputs in `sdk`, isolated runs in `builds`, test records in `tests` and candidate inventories in `release`. Map existing folders by function. Include visible surroundings, approach fixtures and drainage slopes. Isolate construction and seasonal events as variants.

## Establish evidence

1. Search existing material by historic and current names, airport codes, local terms and English equivalents. Fill gaps from operators, designers, local authorities and mapping agencies, then aviation, open-day and passenger imagery. Cover roof, both facades, side walls, bridge interfaces, foundations, boundaries and night windows. For taxi-in, docking, turns and pushback footage, log reviewed time ranges and visible objects. Flag unseen segments.
2. Check the official AIP, aerodrome and parking charts, visual aids, radio facilities, AIRAC date, supplements and notices. Separate capture, upload, effective and access dates. Check completion and reopening records. Reposts, old charts and screenshots alone cannot establish current operation, frequencies or restoration. Record access limits and retrieval paths. See [sources](sources.md).
3. Record one testable claim per [evidence row](../assets/evidence.csv) with source page, figure, author, license and original resolution. Derive uncertain dimensions from a known span. Record perspective controls, residuals and error sources. Resolve conflicting photos by date, viewpoint, lens, renovations and temporary features. Explain the choice.
4. Enter each runway end and facility separately in [facilities.csv](../assets/facilities.csv). Record elevation datum, true or magnetic heading, dimensions, displacement, declared distances, shoulders, turn pads, light systems, spacing, direction, identifiers and service status. Verify field elevation, threshold heights, GNSS procedures and physical antennas separately. Leave unknowns blank and preserve working stock functions.

## Rights by use_scope

| Value | Action |
|---|---|
| `reference` | Observe and make permitted measurements only. Keep photos, video frames, street views, charts, thumbnails and crops out of textures and public repositories. |
| `own` | Review logos, patterns, fonts, identifiable people and third-party inputs even on original geometry. |
| `dependency` | Reference permitted external IDs. Record version, source, necessity and failure behavior. Do not bundle dependency files. |
| `licensed` | Record owner, permission or applicable license, date, derivatives, redistribution, commercial limits and required notices. Recheck against the target platform. |
| `unknown` | Quarantine the input and identify an original alternative. |

Public access, purchase, a noncommercial project or receipt of a photo alone establishes no redistribution right. Review imagery caches, elevation derivatives, embedded fonts, liveries, collaborations and marketing art separately. Runtime and source distribution may have different terms. Use internal references for confidential records.

## Horizontal control

- Record imagery epoch, orthorectification, pixel spacing and positional accuracy. Confirm coordinate order and signs. Transform sources to one horizontal CRS and establish a local metric frame.
- For true bearing `A` clockwise from north, east `E` and north `N`, one convention gives along-track `x = E sin A + N cos A` and rightward `z = E cos A - N sin A`. Calibrate model axes, placement headings, vehicle forward axes and rendering matrices separately. Runway numbers do not define true bearing.
- Derive the axis from same-epoch landing thresholds. Locate physical ends, displacements and starts independently. Threshold separation can differ from runway length. The airport reference point can lie off axis.
- Reserve at least three independent non-collinear controls across the site, including a known side feature such as a curb or bridge base. Set tolerances from source accuracy, clearance and units. A round trip through the same conversion cannot prove orientation. Use a suitable projection and ellipsoidal geodesics for long or precise baselines.

## Axis residuals

Before handing off to lighting and routing, overlay chart thresholds, orthophoto edges, stock definitions or aliases, exported meshes, taxi connections and light designs in the same frame. Sample both thresholds, midfield and both extensions. Record source versions. Read back transformed vertices and repeat after compilation where possible. Label planned stock lights as predictions. Record local inward true bearings and midpoint bearing separately. Include the declination epoch for magnetic headings. Check intentional course offsets before considering any ILS change.

Looking from threshold A toward B, use stations 0 and D, positive right. Positions beyond A and B use `-d` and `D+d`. For measurements inward from B, subtract station from D and negate the lateral offset. Derive separate expected offsets for pavement edges, paint centers and lamp centers. Group by feature and side.

Save this synthetic equatorial case as `checks.json`. From the skill root run `python -B scripts/check_axis.py checks.json`, or use absolute paths. The sample tolerances are illustrative.

```json
{
  "thresholds": [[0, 0], [0, 0.01]],
  "tolerance_m": 0.1,
  "points": [
    {"id":"west","group":"axis","lat_lon":[0,-0.002],"right_m":0,"along_m":-222.639},
    {"id":"east","group":"axis","lat_lon":[0,0.011],"right_m":0,"along_m":1224.514},
    {"id":"north","group":"control","lat_lon":[0.0002,0.005],"right_m":-22.115,"tolerance_m":0.2}
  ]
}
```

- Supply UTF-8 JSON with WGS84 decimal degrees in latitude, longitude order. Order `thresholds` from A to B. Give each point a unique string `id`, measured or exported `lat_lon` and independently expected `right_m`. Optionally set `group`, `along_m` and a positive local `tolerance_m`. With a station, the checker compares planar distance. Otherwise it compares absolute lateral error. At least one known side point must satisfy `abs(right_m) > tolerance_m`. Verify its independence and end assignment manually.
- JSON output includes threshold separation, bearings, stations, offsets and observed minus expected residuals. Exit codes are 0 for samples within tolerance, 1 for an exceedance and 2 for invalid or unsupported input. Per-group `drift_m_per_km` fits lateral residual against observed station and is null below 1 m of span.
- Check outliers and span first. A common shift suggests origin or datum. Growing drift suggests heading, true versus magnetic confusion or pivot. Opposite signs suggest width or reflection. A local step suggests a tile seam. Treat each as a hypothesis.
- The checker projects zero-height WGS84 Earth-centered coordinates onto a local tangent plane near the threshold midpoint and handles the antimeridian. Limit screening to baselines from 1 m to 10 km, samples within 10 km of the midpoint and absolute latitude below 85 degrees. It cannot establish elevation, physical accuracy, threshold displacement corrections, signal behavior, coverage or runtime blending.

## Elevation and imagery

1. Prefer official survey metadata. Record DTM versus DSM, native spacing, coverage mask, date, vertical accuracy, void code, rights and resampling by source zone. Preserve original resolution labels after interpolation. Display zoom and output spacing cannot establish native precision.
2. Decode per source, mask voids before reprojection and check pixel centers, latitude orientation and shared edges. For compatible datums, ellipsoidal height `h = H + N` with orthometric height `H` and geoid undulation `N`. Local or normal heights need the applicable conversion model. Verify signs at several known points. Check SDK object, terrain, AGL and MSL semantics to avoid double corrections.
3. Preserve a stock comparison. Fit the longitudinal profile to controls and interpolate along taxi routes toward the apron. Smooth changes in grade while retaining supported crossfall and drainage. Adjust platforms, slopes and roads locally. Blend continuously to stock with shared edge samples. Prefer stock in voids. Measure grade changes, steps and suspended foundations.
4. Where licensing permits, feather imagery and remove obsolete buildings, temporary barriers, aircraft and duplicate paint. Correct elevation separately.

## Terrain handoff

- Compare stock grading, runway deformation, airport flattening, rectangle priorities and falloffs, secondary heightmaps, streamed TIN and other packages. An omitted profile may still allow automatic grading. Establish ownership before local exclusions. Repeated priority increases can hide overlap.
- Bound coverage from the **actual mesh**. Include outer shoulders, paving beyond thresholds, turn-pad bends, connectors and service roads. Cut cross-sections perpendicular to seams. Check grid dimensions, corner order, voids, units, compiled samples and shared perimeter nodes. Avoid relying on overlapping falloffs to seal gaps. Recheck wheel tracks, building and sign bases, [light supports and optical centers](lighting.md).
- Preserve supported gradients. Only test a constant-height core when justified and accepted after evaluating adjacent elevation differences. In that variant, test explicit equal runway endpoint elevations and zero deformation controls with a shared outer transition. Never import another site's geoid correction.
- If offline profiles pass but wheel contact fails, log the loaded package, terrain detail and station. In DevMode isolate bare terrain from projected surfaces, toggle one layer at a time and obtain runtime ground readings when available.
