# Select the work

Start with the requested deliverable, [rights](survey.md#rights-before-use), target date, operating conditions and [last accepted variant](../assets/project.json). For research alone deliver the [project index](research.md#one-project-index). For production [consume it](research.md#production-intake) or complete missing research in place. Trace only relevant history, active Project XML, package definitions, asset groups and installations. Preserve a rollback point.

- **New or authorized port.** Establish location and status. Set footprint, aircraft, views and hardware budgets. Validate one representative interface before scaling. For a large site partition by operational area and share control points, grade edges and naming.
- **Enhancement.** Identify stock owners. Protect accepted layers. A qualitative art study can use relative controls. A small strip may have no published identifier, taxi graph, lights or services.
- **Repair or delivery.** Enter at 11 or 12 with the relevant prerequisites. Reopen changed dependencies only.

## Acceptance gates

These are [record IDs](../assets/gates.csv), independent of execution order. Mark absences with reasons. Freeze **01–03 → the footprint, grades, routes and stops from 06–07 → placement and details in 04–05 → final systems and services**. Check shared seams before mass placement. Never use a failed or untested gate as proof.

| Gate | Action and exit condition |
|---|---|
| 01 Evidence | Check [module coverage](research.md#plan-before-collecting) and permissions. Hold only unresolved decisions. |
| 02 Coordinates | Independent controls meet horizontal, vertical and orientation tolerances. |
| 03 Ownership | Assign each layer and replacement with neighbor checks and rollback. |
| 06 Surfaces | Reconcile boundaries, routes and stops before paint. Entries, signs and hold nodes agree. |
| 07 Terrain and systems | Check grade, drainage and blends before foundations. Revisit wheels, supports, lights and navigation after placement. |
| 04 Buildings | Fit massing and openings to measured controls. Validate one exported bay or interface before detail. |
| 05 Environment | Check clearance, transitions, LOD and cost in the whole scene. |
| 08 GSX | Use accepted stands. Verify profiles, service sweeps and endpoints. |
| 09 Export or build | Match [authorized inputs](tools.md#project-setup-and-sources), groups, resources, warnings and outputs. |
| 10 Simulator | Prepare applicable [routes](verification.md#simulator-and-flight-checks) for the user. Record only observed results. |
| 11 Repair | Isolate one [failure](troubleshooting.md). Verify the fix and affected controls. |
| 12 Delivery | Verify [inventory, permissions and restore](release.md#release-checks) for each destination. |

Before detail and again on integration, review approaches, airport plan, taxi sightlines and passenger views. Check scale, skyline, grade, landside access, vegetation, sightlines and frame cost together. Prioritize operational errors and visible discontinuities over hidden detail. Use the local authority, operator and actual site for standards, architecture, signs, climate and traffic.

## Subagent reasoning effort

When creating each subagent, choose the lowest effort that can reliably deliver the required quality. Weigh complexity, risk, uncertainty and verification cost. Avoid defaulting every task to the lead agent's highest setting.

| Effort | Typical work |
|---|---|
| Low / Light | Batch downloads, file organization, format conversion, simple extraction |
| Medium | Routine research, classification, summaries, standard production, well-defined local edits |
| High | Complex cross-checks, geometry calculations, detailed modeling, code changes, difficult troubleshooting |
| Extra High | Root causes of complex bugs, conflicting evidence, system design, cross-module coordination |
| Max | Exceptional technical challenges, critical architecture decisions, major quality risks, final integrated review |

Specify scope, intended effort, deliverable, acceptance criteria and verification in each assignment. Set the runtime's supported effort parameter at creation when available. If unavailable, control depth through task decomposition and verification. Never claim a configuration change that did not occur.

Escalate promptly when work stalls, results disagree or checks repeatedly fail. Use an independent higher-effort reviewer when warranted. Protect quality and overall efficiency. Never cut quality to save quota or repeat reasoning just to spend it.

## Resume and stop

Run disjoint research, art and checks concurrently against frozen inputs. Serialize shared XML, atlas, package, installation and [preview](models.md#blender-previews) writes. No routine stage approvals.

Default to one discriminating check and one alternative per unresolved cause. Retry only when evidence or a changed input supports it. On repeated failure preserve the last pass, isolate the dependency and continue unaffected work. Bundle material questions with the missing item, date or view, decision at risk and safe alternative. Ask for user evidence, authority or a simulator observation only when needed.

Stop when scoped gates pass or only external blockers remain. Update `resume`, `open_questions` and changed [test links](tools.md#test-selection) once. Keep variant, decision, reason, completed scope, evidence, blockers and next action. Reuse those records across conversations.
