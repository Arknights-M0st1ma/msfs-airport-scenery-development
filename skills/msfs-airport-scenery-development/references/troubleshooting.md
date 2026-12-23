# Diagnose a reported regression

Record the loaded package and profile, station or stand, view, weather, add-ons and exact action. Pick the smallest test that can rule out a proposed cause. Preserve the failing build and an unaffected control. A plausible reproduction in a model viewer alone cannot identify an engine fault.

## Airport ownership and interaction

| Symptom | Discriminating test | Conditional fix and control |
|---|---|---|
| Two map entries at the same position | Resolve actual directories and links. Compare stock and candidate spawn coordinates and headings before comparing names. Look for diagnostic stands and alternative uses of one bay. | Remove confirmed duplicates. Keep shared real-world markings without offering conflicting simultaneous spawns. Retest AI, ATC and jetway calls. |
| Visible jetway cannot be called | Count model assets, airport bindings, eligible parking keys and callable gates independently. Try one known local parking key and a compatible native container as separate controls. | Repair missing associations first. If animation and reach tests pass, isolate runtime behavior and passenger paths. Confirm a complete native call and return before enabling GSX. |
| Detached cab, folded corridor or floating wheels | For an idle error, compare fixed LODs, pivot count and parking axis. For motion errors, isolate skinning and parent transforms. For one aircraft only, compare door and aircraft origins. | Rebuild the failed interface or remove a proven duplicate transform. Recheck the [local assembly](operations.md), adjacent gates and retract cycle. |
| Signs, masts or windsocks survive broad exclusions | Disable the custom layer. Compare stock only, scenery only and injected facilities. Locate the original anchor and object class, including airport records. | Exclude only the identified source or type. Verify a preserved facility inside or just beyond the boundary and retest required services. |
| Correct painted number, wrong spawn | Overlay chart number, parking reference, aircraft origin, nose stop and GSX stop. Compute uncertainty from chart rounding. | Correct the responsible offset, parking key or route. Test another aircraft, taxi-in, boarding and neighboring stands. |
| Pushback snaps or clips equipment | Capture the first turn, straightening, final heading, disconnect and tug return. Inspect nearby short branches and snap settings. | Compare custom waypoints with snapping disabled only on the suspect route. Check the swept wing and tail. Without a trajectory, keep other solver causes open. |

## Geometry, surfaces and light

| Symptom | Discriminating test | Conditional fix and control |
|---|---|---|
| Faint stripe, double paint or halo | Isolate base texture, overlay and generated markings. Sample the same cross section in color, normal and packed maps through the mip chain. | Verify that the lower layer has no unique markings before removing duplicate pigment and material detail. Check low cockpit angles, wet pavement and grazing light. |
| Stripe closes an opening or three parallel lines step sideways together | Cut sections across the full stripe in final triangles. For coincident steps, compare exported vertices and projection origins. | Cut the full width where the reference shows a break. Align shared samples and projection frames. Check a deliberately continuous entry and remote clipping. A screenshot cannot establish an engine projection defect. |
| Distant vehicles turn white | Force each LOD. Inspect the primitive material, base-color UV set and atlas region. Count textured triangles whose three corners share one UV. | Restore a mapped simplification where needed. If source UVs survive, check compiled quantization, mip bleed and streaming. Identify intentional point samples before blocking. |
| Approach lights diverge from the runway | Compare both surveyed ends, pavement, paint, active runway, starts and extensions independently. Distinguish translation, drift and mirroring. Identify the active nav source. | Correct the failing layer. Compare inherited and owned runway variants if they disagree. Verify course indications in flight before attributing a navigation fault. |
| Center samples pass but wheels bounce | Sample both wheel tracks, outer turn pads, shoulders and joins. Isolate auto-grading, runway deformation, rectangle edges, underlying TIN and terrain detail. | Separate the traffic surface from the transition and share their boundary. Test a level core only with site evidence and explicit acceptance of the slope tradeoff. Repeat the same taxi run. |
| Light floats above a lens or rows disappear after grading | Compute ground, feet, head origin, support plane and preset offsets separately. Change time and viewing direction to isolate beam cutoff, masks or occlusion. | Couple fixed-elevation heads to emitters and recompute legs. Preserve terrain-relative fixtures. Check documented gaps before adding any directional helper. |

## Build and delivery

| Symptom | Discriminating test | Conditional fix and control |
|---|---|---|
| Exit code zero but objects missing, or old identity after a rename | Check the matching error report, variant, loaded path, content history, layout, final ZIP and alias resolution. | Check the alias for an inherited runway or the starts and nav references for a replacement. Follow [release checks](release.md#release-checks). Never patch an index by global byte replacement. |
| GSX still works but the attachment hash changed | Compare the frozen archive hash and member list. Check configuration, companion scripts and instructions separately. | Confirm the intended membership change, then refresh the delivery record. Preserve verified routes. Moving a README to the listing changes the ZIP even when both executable inputs match. |

## What transferred between the two airport projects

- **Jetways.** A native moving section restored a working call at one site. Reusing its attachment offset at another left a folded bridge. The second case required removal of a redundant pivot and a site-specific parking axis. Test the binding strategy again at each field.
- **Runway alignment.** One fitted surface already deviated from the surveyed line. At the other site the custom surface tracked the surveyed ends, while the active runway still controlled a different light axis. Measuring both ends and extensions identified different layers to change.
- **Terrain.** A successful local grade correction left old approach supports too low. The other airport had a documented longitudinal slope. Recheck every vertical dependency after grading and preserve measured slope where applicable.

Use the [dependency table](workflow.md#reopen-dependent-checks) to define the regression scope. Record confirmed errors, plausible mechanisms and untested engine effects separately.
