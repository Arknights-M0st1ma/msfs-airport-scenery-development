# Native jetway production

Start with [stand bindings](operations.md#jetway-integration). Prove one installation per distinct interface before batching. Retain an unchanged control. Use [tools](#tools) and [mandatory acceptance](#acceptance).

## Stand coverage

- Design for **every common passenger type and derivative the stand can reasonably serve**, including aircraft absent from current schedules. Establish the roster independently of installed files. Check usable stand dimensions, span, fuselage length, safe stop positions, wing and tail clearance, adjacent occupancy, service space, integral stairs and propeller discs. Record the physical or operational basis for each exclusion. Reconcile SDK, paint and GSX constraints. An artificially low profile cap cannot justify an exclusion.
- Index local add-on, default and AI sources separately. Compare datum, gear, length, exit index and class, longitudinal and lateral location, sill, normal, hood inputs and parking mode before grouping. Retain each variant and version. Search for missing boundary data only. Log absent, encrypted, inherited or suspect exits as unresolved. An AI proxy or a generic door envelope can expose a design limit but cannot clear a particular add-on.
- Reuse existing fleet records after checking source hashes and conventions. For older reach reports map `origin_RFU_m` to `door_rfu_m`, `static_proxy_m` to `sill_m` and `wing_span_cfg_m` to `span_m`. Retain gear offsets and normalized yaw. Split grouped variants before applying individual sidecar deltas. Confirm fuselage and stand fit independently of the automatic span screen.
- Never move a valid stop, invent a type whitelist, edit aircraft, relax service detection or lose another type to get a pass. Resolve the limiting structure or document the remaining gap. A genuine survey correction reopens all dependent checks.

## Rig and art

Copy [jetway.json](../assets/jetway.json) per design. Every dimension, limit, clearance, test offset and stand in it is synthetic. Use one unique stable container title per distinct rig. Generate a fresh source scaffold outside the skill. It contains two mesh-free glTF LODs, external animation buffers, ModelInfo, CFGs and a navigation graph. Add authorized artwork separately. Preserve mount TRS and channel targets when replacing art or packing buffers.

| Frame or mount | Contract in metres and degrees |
|---|---|
| `Pedestal` | Single ground pivot, Y up, unit scale. Keep the fixed corridor outside the moving hierarchy. Match its opening, floor and axis at local grade. For this basis, parked arm true bearing = object heading − 90° − stowed base heading. Check against a second measured point. |
| `BaseAxis → Sleeve → Head` | `IK_MainHandle` starts at `axis_m`. Heading turns about Y. Bank slopes the tunnel about Z. Sleeve X is absolute pivot-to-head length. `stow` gives base heading, length and swivel heading. `rates` gives main °/s, slide m/s, swivel °/s and lift m/s. |
| `CounterRoll → Swivel → Contact` | `IK_SecondaryHandle` cancels bank before independent yaw and pitch. Keep Contact on +X at the upper outer sill midpoint. `Cabin`, `Slew`, `Tunnel`, `Extend` and `Level` adapt local +Z to +X with a single +90° Y rotation. |
| `Level → Carriage → Hydraulics → Floor` | Branch off CounterRoll before swivel. Set positive carriage setback and wheel radius. `IK_WheelsGroundLock` translates Hydraulics along signed Y. Steering and rolling share the axle. Upper stairs follow carriage, ground feet follow lift. |
| Two reversible lanes | Each runs from Swivel through Head to two BaseAxis anchors. `lane_m` gives side offset and entrance inset. Check passage at both travel extremes, interaction presets, graph edges and exit tags in both LODs. |

Attach rigid meshes directly at named mounts. In local Z the outer Tunnel spans 0 to `outer_m` and the moving Extend spans −`inner_m` to 0. Match [registered views](models.md#representative-stand) for panel rhythm, window recesses, roof rails, lift housing, cable runs, stairs and fixed joint. Keep longitudinal UV density through section changes. Distinguish coated panels, metal, backed glass, woven rubber and foam by roughness, depth and silhouette. Simplify hardware first. Preserve the opening, moving seams, pads and functional mounts across LODs. Use [material checks](models.md#material-production) before any preview.

## Seal and reset

- `hood_m` sets half frame width, height above sill and depth back from Contact. Anchor the rear folds to the frame. Fit a continuous rounded pad to each Deployment mount and the crown to Top_Vertical. In Cabin space +Z faces the aircraft.
- Six Asobo hood inputs drive eight hood channels. Side bends scale pleats in depth. Two nested crown followers multiply square-root scales so both sides carry the top. Each nonnegative deployment angle drives a bounded positive X crank. Top horizontal and vertical signed percentages use a neutral middle key. Roll and steering have separate clips.
- Use the supplied curves unless the measured geometry or SDK changes. Optional `rig.hood` fields are `bend` pairs [fraction, depth scale], `deploy` pairs [input degrees, crank degrees], `trim` [depth fraction, vertical metres] and `rates` [bend %/s, deployment °/s, top %/s]. Keep input range separate from physical tilt. A small input clamp loses travel. Reversed rotation pulls the top away. Independent trim alone leaves the crown behind.
- Store `hood_inputs` in native order [left bend %, left angle °, right bend %, right angle °, horizontal %, vertical %]. The two signed top values map from −100…100 to 0…1. Confirm against the installed behavior templates.
- Check live inputs, installed templates, Standard declarations, targets, interpolation, times and values in source and package. Replay asymmetric deploy, hold, release and zero inputs. Check continuous side and top overlap, compression against representative sections, door swing, leaks, drag and exact return. Zero commands should leave the hood stowed. Avoid timers or a GSX-only switch. Only observation can establish actual seal contact.

## Motion envelope

1. Use stand-local [right, forward] metres relative to parking, true headings and ground slopes [rise/right, rise/forward]. Measure pivot and nose bar independently. Vary parking and yaw around [spawn and rotated nosewheel alignment](operations.md#stand-and-route-geometry). Include pitch, load, strut and survey uncertainty in sill bounds. Resolve multiple bars by their documented applicability.
2. For level approach use `head = door + outward unit normal × (contact arm + gap)`. Sleeve length is the 3D pivot-to-head distance. Derive bank from rise over run and swivel from the residual door angle. Pre-contact can require **more compression** than docking. Keep explicit linear and angular reserves through both legs. Check auxiliary pitch and real ground variation separately.
3. At sleeve X = L, check intersection of [0, outer] with [L − inner, L]. Preserve minimum engagement at full extension and head clearance at compression. A short bridge may need unequal tubes and a narrowed inner return inside a measured rotunda pocket. Verify trim and rails clear the mouth throughout. Uniform scaling or wider XML limits cannot create physical clearance.
4. Compare each LOD against the same controls. Refine sampling near limits. Sweep full width, wheels, stair feet and pads against final terrain, parked hull, neighboring bridges, fixed structures and staged GSX equipment. Use the actual moving parents and rate limits for uncertain paths.

## Tools

Run from the skill root with Python 3.9+. Copy the design to the project. The example sets `rig.title` to `Bridge` for filenames and GUIDs. Use new paths. Keep fleet data private.

```sh
python -B scripts/jetway_fleet.py --addon ../flyable --default ../stock --ai ../traffic > ../fleet.json
python -B scripts/jetway_reach.py ../design.json ../fleet.json --summary
python -B scripts/jetway_rig.py ../design.json --out ../Bridge
python -B scripts/jetway_rig.py ../design.json --check ../Bridge
python -B scripts/jetway_mesh.py ../design.json ../Bridge/model/Bridge_LOD00.gltf ../Bridge/model/Bridge_LOD01.gltf
python -B scripts/jetway_rig.py ../design.json --check ../Bridge --hood-fleet ../fleet.json
```

1. **Index.** Supply disjoint [authorized](survey.md#rights-before-use) aircraft roots only. Add `--gsx` to fleet and reach only when cleared to read adjacent aircraft `gsx.cfg` files for separate gear and exit sensitivity. Check live precedence independently. The scanner reads nested [flight_model.cfg](https://docs.flightsimulator.com/msfs2024/retail/content-configuration/cfg-files/flight_model.cfg/), index-zero gear and forward left passenger exit, adding datum in feet before conversion. Success needs only one candidate. Review unresolved variants. `--reuse ../fleet.json` trusts path, size and timestamp. Redirect elsewhere. Omit for fresh hashes.
2. **Reach.** External fleet replaces examples. For hand records use unique IDs, origin-relative right/forward/up, static-height-inclusive sill and signed port yaw near −90°. Label addon, default, ai, reference or envelope. Preserve unknowns. Set stress ranges, decreasing gaps to zero, Hz, reserves, `test_normals` and half-width `sweep_radius_m` including appendages. Inspect `by_source`, exclusions and `boundaries`. Joint margins cover approach and contact. Lift and obstacle discs use sampled ramps, planar axle lock and mirrored return. Read full failures. Failed targets skip replay. Timing and hull clearance need separate checks.
3. **Assembly.** Generate then check parents, TRS, controls, curves and graph. Add art before mesh and hood checks. Measure Sill, Contact, Rolling, Tunnel, Extend and optional SleeveDetail3 in all rigid external-float LODs against `tolerance_m` and `mouth_m` [clear half-width, bottom Y, top Y]. Inspect packed assets separately. Assign `SealFoam` to Deployment pads and Top_Vertical. With verified tracks the hood check samples 30 Hz projected travel and vertical overlap. Flag missing, clipped or stationary inputs. Register the SimObject group.

## Fault isolation

- **Missing or folded.** Compare [bindings](operations.md#jetway-integration) with a known native container. Check duplicated drums, reversed fixed spans, grade anchors and parked axes across LODs.
- **Torn or twisted.** Rebuild world transforms at bind and intermediate poses. Compare indices, inverse binds and baked curves. A skin under a moving parent can receive motion twice. Use one rigid parent per part, bake art scale and remeasure the sill.
- **Wrong door.** Compare native main exit, visible sill, [jetway endpoint](https://docs.flightsimulator.com/msfs2024/retail/programming-apis/simconnect/api-reference/structures-and-enumerations/simconnect_jetway_data/) and GSX preference in one frame. Log pose before call, at lock and after guidance. Compare residuals with exit spacing, displacement, contact arm and approach limits. Cross-check the variant at a stock gate and a control aircraft here. Use supported vendor corrections.
- **Stairs or stalled passengers.** Isolate native then GSX at identical pose. Check active stop and aircraft overrides, preferred door, actual endpoint, `hasjetway`, bus and stairs. A distant endpoint can trigger fallback. If aligned inspect attach/detach references, moving lanes and competing calls. Log the first failed stage. Preserve detection limits.

## Acceptance

1. Per stand require the complete eligible roster, positive margins through docking and return, physical clearance, seal replay, matching LODs and package bindings. Separate default and add-on geometry, AI proxies, envelopes, references and profile sensitivity. Missing exits, skipped paths or unknown collisions leave claims open.
2. Sample flyable variants covering distinct installations, compression, reach, low and high sill, limiting angles and clearances. Log build, gate, version, load, stop, weather and command. Label any substitutions.
3. Across spawn and taxi-in observe native approach, door, seal, hold, level floor, wheels, release, full stow, reconnect, reload, LODs and neighbors. For GSX claims require separate observed boarding, deboarding, withdrawal and push clearance. Reuse [unchanged evidence](verification.md#select-checks). Recheck each new placement, grade, dimensions and fleet.

## Field evidence

| Baseline | What the evidence supports |
|---|---|
| RJNW Fix521, Fix522 and Release523 acceptance record | Native and GSX L1 longitudinal definitions differed by about 8 mm. The observed aft contact and stairs fallback did not identify the original solver fault. Preserving stops and replacing the moving assembly restored alignment. The subsequent hood correction addressed clamping, rotation sign and crown travel. The user accepted connection and appearance on 0.5.22 with FSLabs A321neo and FSS E195 at stands 3 and 4. The 0.5.23 repack had no separate flight. |
| RJCB R10B, R10C and R10F, packed reach and mechanism reports | Applying the extra parent reproduced a large cab offset offline. Runtime double transformation remains a hypothesis. Removing the duplicate drum and reversed fixed span addressed folding. Reusing the corrected controls with site-specific tubes resolved short-bridge travel extremes. The 10F user pass was general. The 17 flyable configs in 12 groups, one reference, 19 AI jet proxies and 384 nominal LOD round trips were offline evidence. |

Neither report establishes a complete GSX passenger cycle. Reuse the mechanisms and tests. Keep airport artwork, measurements, private profiles and test claims project-local.
