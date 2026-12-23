---
name: msfs-airport-scenery-development
description: "Build, enhance or troubleshoot airport scenery for Microsoft Flight Simulator 2024, including authorized ports into MSFS 2024. Use for airport SDK projects, runway alignment, jetways, GSX profiles, simulator regressions and Community package reviews. Skip flight planning, aircraft systems and unrelated 3D work."
---

# MSFS 2024 airport scenery

## Establish the target

1. Identify the requested output, accepted baseline, active restrictions and evidence of the failure. Read project instructions, status, relevant commits, issues and test records. Follow the actual Project XML through package definitions and asset groups to the loaded variant. Resolve mismatches between the repository, installed files and handoff before editing.
2. Protect local changes and accepted work. Reuse the project's generators and tools. For a defect, isolate one reproducible case. For a new airport, calibrate the runway and independent controls, then prove one runway entry and a representative stand before scaling up.
3. Decide who supplies each affected layer. Record what to keep, replace and restore. Leave unobserved stock behavior unknown. Confirm rights for reference, derivation and redistribution separately. Use original or authorized assets only.

## Load only the relevant resource

| Task | Start here |
|---|---|
| Plan or resume an airport, choose acceptance gates | [Workflow](references/workflow.md) |
| Reproduce a reported fault and select a control | [Troubleshooting](references/troubleshooting.md) |
| Establish sources, survey control, terrain and uncertainty | [Survey](references/survey.md) |
| Model buildings, vehicles, static aircraft, materials and LODs | [Models](references/models.md) |
| Align paint, pavement, transitions and exclusions | [Surfaces](references/surfaces.md) |
| Integrate stands, routes, navigation, jetways or GSX | [Operations](references/operations.md) |
| Place lights or diagnose night visibility | [Lighting](references/lighting.md) |
| Inspect exports, builds, flight tests and regressions | [Verification](references/verification.md) |
| Hand off sources, verify downloads or prepare Flightsim.to | [Release](references/release.md) |
| Select scripts, inputs and templates | [Tool contracts](references/tools.md) |
| Check current SDK or platform rules | [Primary sources](references/sources.md) |

## Execute and report

Resolve resource paths relative to this file. Run bundled checks with Python 3.9+ and explicit project paths. Write outputs outside the skill. Use the existing workspace or initialize a fresh planning directory with `scripts/init_project.py`. Keep prior artifacts available for comparison.

Change one layer at a time. Check the exported or compiled result against independent evidence and repeat affected neighboring tests. Follow the user's authorization for builds that launch the simulator, installation, external uploads and publication. If a runtime check is unavailable, finish independent work and give a reproducible test.

Report the exact variant, evidence, remaining uncertainty and rollback. Distinguish authored, exported, compiled, installed, simulator-tested and published states. Label offline previews. A successful build or merged change alone cannot establish runtime behavior. Never use these results for real-world navigation.
