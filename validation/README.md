# Validation and packaging

Run from the repository root. Use a fresh output directory for each rehearsal. Keep generated files outside the installable skill.

## Format and discovery

Follow the [Agent Skills specification](https://agentskills.io/specification) and [Codex skill guide](https://developers.openai.com/codex/skills/). Install the official [skills-ref](https://github.com/agentskills/agentskills/tree/main/skills-ref) validator separately for authoring. If available, also run the Codex skill creator's `quick_validate.py` with the skill directory as its argument. These dependencies are separate from the offline airport tools.

```sh
skills-ref validate skills/msfs-airport-scenery-development
skills-ref to-prompt skills/msfs-airport-scenery-development
```

Verify one matching name, description and path in the prompt. In an isolated repository install the tested directory under `.agents/skills/`. Check the local skill picker or the Codex app server's `skills/list` response. Require the expected enabled path and display name. Exercise explicit invocation and review these routing cases with only the available skill names visible first.

| Request | Expected decision |
|---|---|
| Collect sources for a new MSFS airport and hand them to a modeler | Plan all applicable needs before searching. Deliver the joined evidence index and exceptions. Stop before production. |
| The apron looks dark from a parked cockpit | Check active light bindings, receiver zones and occlusion. Use matched user observations. Keep SDK compilation separate from runtime testing. |
| Audit PAPI and approach lights drifting off my MSFS 2024 airport runway | Select survey and lighting. Compare independent thresholds and a lateral control. |
| Verify GSX stands against my MSFS airport XML without moving routes | Select operations and tools. Derive expectations independently and compare protected fields. |
| A jetway folds at rest in a custom MSFS airport | Select diagnostics and operations. Compare fixed LODs and pivots before changing IK. |
| A short bridge reaches a single airliner. Is the stand ready? | Check the stand roster, both parking references, approach compression and physical engagement. Keep AI, door estimates, native observation and passenger flow separate. |
| Convert an MSFS airport to X-Plane 12 | Choose the target simulator's workflow. |
| Teach a real missed approach | Skip this skill. |
| Illustrate an airport at sunset | Choose the image workflow. |

A correct directory listing demonstrates discovery. Selection varies with the model, available skills and prompt. The explicit skill name remains available when implicit selection is ambiguous.

## Reproduce the checks

```sh
python -B -S skills/msfs-airport-scenery-development/scripts/selftest.py ../skill-check
python -B -S validation/check.py --result ../skill-check/tests/results.json
```

The [recorded case set](results.json) covers initialization, evidence relationships, axis errors, grid shapes, SDK inputs, route connectivity, jetway keys, UVs, GSX fields and archive changes. Verify zero exit status and compare case identities. A deliberately broken fixture passes only when the expected error is detected. Synthetic ZIP hashes vary with timestamps. The repository check also verifies local Markdown links and fragments, direct resource discovery, template structure, Python syntax and CLI entry points.

The airport utilities use the Python 3.9+ standard library. The recorded run used Python 3.12 on Windows. Syntax checks do not establish runtime compatibility on all platforms. No simulator, SDK compiler, AI traffic, GSX runtime or publishing service is required for these checks. Never install the synthetic airport fixtures.

## Lightweight workflow trials

Use synthetic data in fresh directories. No SDK, network, flight or release is needed.

| Scenario | Selection and expected result |
|---|---|
| New daytime grass strip | Start in `new`. Index available survey evidence. Calibrate three independent controls, then check an off-axis edge. Skip jetways and GSX. A paint edit retains eligible survey results. Mirroring one edge must fail the axis check and reopen its dependent flight case. Restore and rerun the failed case. |
| Existing water aerodrome, first local project | Start in `enhance`. Use one permitted reference for two qualitative claims. Leave the water runway and services untouched. For a dock repaint check the material first. Use a matched view only for unresolved appearance questions. Avoid requiring an invented identifier, metric placement, a night search or a local taxi graph. |
| Mixed apron batch | Check vehicles, signs and poles statically. For an unresolved visual issue use one group view. Queue a terminal view only for a distinct remaining question. Reuse the unchanged tower frame. Repeating a full audit alone should schedule no new renders. |
| Jetway transfer | Run the synthetic design and generate a rig in a fresh directory. Reparent its carriage in one LOD or narrow the sleeve pocket. Require rejection even if one final door position still fits. A bare rig must fail the art check. |

Keep the visual and simulator cases untested during these trials. Inspect `triage.py --full` for complete coverage of declared cases. It cannot infer missing checks.

### Cross-region review

Two fictional planning trials exercised the CLI paths below. All names, measurements and permissions were synthetic. Neither trial validates national rules or operational behavior.

- **Seasonal Norwegian strip.** Three high-latitude controls passed. The axis check caught a 15.27 m discrepancy against a 1 m tolerance. An expired chart and uncleared freeware failed. A capture-only note required currency review. Hold geometry for dated operator evidence while retaining original concept work.
- **Brazilian hub pier.** An independent grid plan caught a missing row. Strict network checks rejected a bridge on an ineligible stand. An edited GSX heading failed and reopened the profile and dependent service case. Grade and stand proofs remained reusable. A runtime grant failed source transfer, display media failed as material, and a repack with a fresh digest failed without its required notice.

## Package a tested commit

Use PowerShell from a clean checkout. Keep the ZIP outside the repository.

```powershell
$name = 'msfs-airport-scenery-development'
$zip = "../$name.zip"
if (Test-Path -LiteralPath $zip) { throw 'Output exists' }
git -c core.autocrlf=false archive --format=zip --prefix="$name/" --output="$zip" "HEAD:skills/$name"
if ($LASTEXITCODE -ne 0) { throw 'Archive failed' }
Get-FileHash -LiteralPath $zip -Algorithm SHA256
```

Compare archived paths and bytes with the selected Git tree. Extract into an empty test location. Repeat both validators, discovery and the self-test using the extracted scripts and a new output path. Pass the extracted skill directory as `--skill` to `validation/check.py` together with the new `--result`. Exclude repository documentation, validator dependencies and private project evidence from the skill ZIP.
