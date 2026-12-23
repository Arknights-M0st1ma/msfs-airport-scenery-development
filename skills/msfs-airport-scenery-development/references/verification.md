# Build evidence, simulation and regression

Use the sections matching the available environment and authorization. Stop each claim at its highest supported evidence level.

## What each check establishes

| Stage | Inspect or automate | Evidence still needed |
|---|---|---|
| Editable | Parameters, dependencies, asset records, coordinate residuals and generation differences | Source reliability, epoch, rights and visual judgment |
| Exported | glTF structure, buffers, textures, GUIDs, LODs, XML, parking graph, projection ownership and inventory | SDK recognition of extensions and inherited references |
| Compiled | Exit code, same-run error report, manifest, layout, BGLs, textures and runtime files | Loaded draw order, navigation and lighting |
| Installed | Target, hashes, unique active package and add-on order | World Map entries, actual spawns, reload and interactions |
| Simulator tested | Matched captures, coordinates and performance records | Per-scenario results, functional coverage and limitations |
| Published | Remote tag, attachment hashes, page and visibility | Distinguish private preview, pending review and public download |

## Reproduce the toolchain

- Start with dependency locks and build scripts. Use the matching official Blender exporter or the project's glTF, BIN and XML generator. Existing pipelines may use NumPy and Pillow for surfaces, SciPy or GDAL for terrain and masks, and ModernGL for offscreen views. Add dependencies only when needed. Preserve versions and random seeds. Avoid global environment changes.
- Generate models, LODs and textures first. Then emit bitmap descriptors, model indexes and stable GUIDs. Write placements and airport XML last. Keep geometry, materials, scene references and operational data separately testable.
- Log input hashes and output inventory. Regenerate in a fresh directory. Compare missing files, references and unexplained differences against the accepted variant. Source all dimensions, coordinates, light positions, labels and expected counts from local evidence. Binary string matches alone cannot prove runtime behavior.

## Offline checks

1. Run the applicable [bundled tools](tools.md) on the actual SDK inputs. Use a local [glTF validator](sources.md) for accessors, geometry and animation. Inspect winding, degeneracy, tangents, normals, UVs, per-LOD bounds, image sizes, alpha sorting, atlas bleed and terrain seams. Confirm preview GLBs derive from the delivered meshes. Compare generator inputs, exported scene and package contents.
2. Reuse the project renderer. Prefer one process, one offscreen context and serial stills. Limit concurrency and release resources. Share browser sessions when used and close only task-owned instances.
3. Save camera position, direction, field of view, clipping, exposure, time, weather and seed with each frame. Render both versions through the same path and recapture mismatched settings. Select relevant cockpit, passenger window, pushback, pavement junction, both approach, low oblique and detail views. Label offline lighting, stock predictions, approximate wet surfaces and engine-specific material gaps explicitly.

## SDK build and installation

1. Freeze the variant and one entry point. Record tool paths, SDK Core, simulator build and platform. Inspect wrappers first. Package Tool can launch the simulator. Respect separate permissions for compilation, launching, deployment and flight tests. If unavailable, deliver reproducible inputs or check an existing build read-only.
2. Use the installed [SDK help](sources.md) or DevMode. Set the intended project XML, isolated output and temporary paths, and rebuild mode as needed. Save command, timestamps, logs and error reports. Verify the wrapper selected the intended layer and variant.
3. Check the return code **and** same-run errors, warnings, Package Validator, manifest target and version, layout sizes, key groups and textures. Check output names derived from source folders. Where authorized and supported, sample compiled UVs, lamp positions, references and textures in the project's own output. Leave protected third-party internals untouched.
4. With the simulator closed and installation authorized, back up the existing package and service profiles. Install one candidate through the intended path. Ensure stale BGLs and duplicate links cannot load. Preserve failures and logs. Verify rollback and follow the [release checks](release.md).

## Simulator and flight checks

Run only with authorization. In the [test log](../assets/test-runs.csv), record artifact digest, variant, SDK and simulator builds, nav cycle, aircraft, load, time, weather, camera, add-ons, steps, expected outcome and observations. Use pass, fail, untested or not applicable per case. Start with blocking defects. Compare stock alone, then the candidate alone, then add navigation and service packages individually under matched conditions.

| Route | Observe | Preserve for diagnosis |
|---|---|---|
| A. World Map to stand | Count starts and stand keys. Check position, heading, cold spawn, wheel marks, doors, boarding side, tower, facade signs and landside. | Map selection, stock and candidate views, actual loaded path |
| B. Taxi in, dock and push back | Compare taxi-in with direct spawn. Request native docking, check door contact, retract, reconnect and reload. Separately test GSX service vehicles, passengers, both push directions, disconnect and tug return for the intended aircraft. | Rotunda and nose in one view, door, adjacent aircraft, vehicle withdrawal order, final position, heading and logs. Distinguish unavailable service from failed motion. |
| C. Apron, runway and exit | Traverse each connector both ways. Check surface signs, upright signs, openings, paired lines, holds, guidance and AI. Follow both wheel tracks through acceleration, turns and shoulders. Inspect drains, windsocks and grass transitions. | Station, offset, speed, wheel, view direction and terrain detail. Repeat matched clear and snow views where applicable. |
| D. Both approaches and departures | Fly day and night from far, middle and near final through threshold crossing. Check PAPI transitions, sectors, flash sequence, gaps, slope and end identity. Where applicable verify ILS identification, capture, localizer and glide indications. Retest with alternate nav sources. | Aircraft, stabilized path, nav cycle, lateral view of housings and optical centers. Check range, glare and leaks in low visibility, rain, fog or snow. |
| E. Night return | Check centerline, edge, guard lights and illuminated signs for color, direction and omissions. Check apron footprints, glass transmission and facade lettering. | Matched near and far exposures, reverse view and local obstructions |
| F. LOD, performance and rollback | Inspect transitions, white vehicles, static aircraft and glass from cockpit, window and ground. Fix graphics, cache state and duration. Warm up and compare CPU and GPU frame times, frame-rate lows and VRAM. Reload and disable to check residue. | Range, object detail, weather, platform and baseline versus candidate readings. Capture continuous changes if needed. Texture estimates cannot establish actual residency. |

## Close a regression

Use the [regression record](../assets/regression.csv) to link reproduction, control, hypothesis, confirmed evidence, one change, tested version, negative control, adjacent checks and rollback. Record each conclusion independently.

- **Offline defect removed** requires an artifact comparison that detects the old fault and passes on the new one.
- **Simulator symptom cleared** requires a matched retest of the original action and affected neighbors.
- **Root cause established** requires evidence isolating the cause from plausible alternatives.

Issue state, a merged change or overall acceptance cannot replace local evidence. If tests remain outstanding, preserve the latest accepted build and specify the next action and conditions.
