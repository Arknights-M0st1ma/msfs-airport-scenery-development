# Select the work

Start with the requested output and last accepted variant. For existing work, resolve Project XML through package definitions and asset groups. Check installed paths and only the history needed to explain discrepancies. For a new project, use the existing pipeline or [initialize records](tools.md). Record target date, footprint, aircraft, performance budget and permitted operations.

- **New build or authorized port.** Prove a representative area before scaling. Choose an entry and stand if present. Confirm port rights, units and orientation first.
- **Enhancement.** Identify stock owners and touch only affected layers. An art-only extension may need no local airport graph.
- **Fix.** Start at 11. Use one [discriminating test](troubleshooting.md), then reopen dependencies. For delivery only, start at 12.

## Acceptance gates

Choose gates by deliverable. A visual mock-up may use relative placement. Require calibrated controls before claiming geographic accuracy or changing operational geometry. Parallelize independent research, modeling and static checks. Share one frozen coordinate frame and one [Blender preview queue](models.md#blender-previews) across workers. Serialize shared XML, atlas, package and installation writes. Use [gate records](../assets/gates.csv) or equivalent. Mark absent features inapplicable with a reason. A failed or untested check cannot support acceptance.

| Gate | Input and action | Stop when |
|---|---|---|
| 01 Evidence | Index current local claims and rights | [Evidence is sufficient](survey.md#reuse-local-evidence) for the next decision |
| 02 Survey | Calibrate horizontal and vertical frames | Independent controls meet the stated error budget |
| 03 Ownership | Map stock, dependency and custom layers | Each exclusion has a purpose, surviving control and rollback |
| 04 Buildings | Export a measured facade or interface | Ground contact, orientation and openings match controls |
| 05 Environment | Place visible assets by use and clearance | Reloaded LODs, material response and service envelopes pass |
| 06 Surfaces | Reconcile registered paint and operational geometry | Entries, stops, labels and owned routes agree |
| 07 Terrain and systems | Freeze graded footprint before final light placement | Wheel tracks, supports, light axes, retained navigation and applicable [jetway geometry](verification.md#jetway-acceptance) agree with evidence |
| 08 GSX | Derive requested service from accepted stands | Sections, vehicle sweep and endpoints pass offline checks |
| 09 Export or build | Audit frozen inputs and requested output | Expected counts and references match, warnings addressed |
| 10 Simulator | Batch applicable [routes](verification.md#simulator-and-flight-checks) | Each claimed behavior has a matching observed result |
| 11 Repair | Isolate a fault against a known control | Original case and affected neighbors pass at the claimed level |
| 12 Delivery | Check final inventory, terms and restore | [Release checks](release.md#release-checks) support the stated distribution |

## Resume and stop

Update only changed records. In the project status keep variant, key decision and reason, evidence pointer, next action and blockers. Link existing results instead of copying logs. Reread only after a change, contradiction or invalidated dependency.

Proceed without stage approvals within authorization. For a blocking uncertainty, isolate the affected layer, continue independent work and bundle the minimum questions or flight checks. Stop once the scoped gates pass. Report unresolved gaps separately without polishing accepted neighbors.

Reopen shared consumers using the [risk tiers](verification.md#select-checks), even if their own files are unchanged.
