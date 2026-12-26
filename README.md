# MSFS 2024 Airport Scenery

An [Agent Skill](https://agentskills.io/specification) for building, enhancing and diagnosing Microsoft Flight Simulator 2024 airports. The skill supports authorized ports into MSFS 2024, stand and jetway integration, GSX profiles, flight-test regressions and Community releases. It is for simulator development only.

[Entry point](skills/msfs-airport-scenery-development/SKILL.md) · [Workflow](skills/msfs-airport-scenery-development/references/workflow.md) · [Diagnostics](skills/msfs-airport-scenery-development/references/troubleshooting.md) · [Offline tools](skills/msfs-airport-scenery-development/references/tools.md) · [Validation](validation/README.md)

Check [rights before access](skills/msfs-airport-scenery-development/references/survey.md#rights-before-use). Create original work from permitted real-world evidence. Other authors' scenery, compiled content, art, profiles and code require explicit authorization for each action. Public showcases may inform quality only.

## Install one copy

Version 1.4 adds an [airfield integration check](skills/msfs-airport-scenery-development/references/alignment.md) and an offline comparison of signed offsets at both runway ends. Existing records remain compatible.

**Current source.** Copy the entire [skill directory](skills/msfs-airport-scenery-development) from one tested commit. Keep the directory name. For Codex, use `.agents/skills/msfs-airport-scenery-development/` inside the target repository, or `$HOME/.agents/skills/msfs-airport-scenery-development/` for one user. Other clients may use different discovery roots. The repository's own `skills/` folder is a distribution source. Copy only its named child, including scripts, assets, references and optional Codex metadata.

**Tagged version.** Download `msfs-airport-scenery-development.zip` from the [latest release](https://github.com/Arknights-M0st1ma/msfs-airport-scenery-development/releases/latest) or [build it from a tested commit](validation/README.md#package-a-tested-commit). Use the named installable asset. Run the following PowerShell commands from the download directory after selecting your active skills root.

```powershell
$ErrorActionPreference = 'Stop'
$name = 'msfs-airport-scenery-development'
$zip = "$name.zip"
$root = Join-Path $HOME '.agents/skills'
$target = Join-Path $root $name
if (Test-Path -LiteralPath $target) { throw "Already installed at $target" }
Expand-Archive -LiteralPath $zip -DestinationPath $root
Get-Item -LiteralPath (Join-Path $target 'SKILL.md')
```

To upgrade, locate the active copy, back up local changes and replace the whole directory. Avoid duplicate or mixed versions. Restart the client if its list is stale. Check the actual path and display name in the skill picker.

## Invoke

Use `$msfs-airport-scenery-development` explicitly in Codex for narrowly phrased tasks. Recent CLI versions can initially expose only skill names and locations. See the [Codex skill guide](https://developers.openai.com/codex/skills/).

> Use $msfs-airport-scenery-development to compare the active runway, lights and markings with the surveyed thresholds. Preserve the accepted taxi network.

> Use $msfs-airport-scenery-development for research only. Prepare the airport evidence index and flag production decisions that still need a current chart or a better view.

> Use $msfs-airport-scenery-development to investigate an idle jetway that folds over itself. Identify one control stand and the runtime checks still needed.

## Architecture

- [SKILL.md](skills/msfs-airport-scenery-development/SKILL.md) declares the trigger, boundaries and direct routes to each technical module.
- [agents/openai.yaml](skills/msfs-airport-scenery-development/agents/openai.yaml) provides Codex UI metadata. The workflow has no client-specific tool dependency.
- [references](skills/msfs-airport-scenery-development/references) contain task-specific criteria and failure tests. Read only the relevant modules.
- [Research handoff](skills/msfs-airport-scenery-development/references/research.md) covers collection, the needs register and production intake. [Apron lighting](skills/msfs-airport-scenery-development/references/lighting.md#floodlight-tools) includes a parametric mast and offline coverage checks.
- [scripts](skills/msfs-airport-scenery-development/scripts) provide offline Python 3.9+ standard-library checks and synthetic regressions. Run them with explicit workspace paths.
- [assets](skills/msfs-airport-scenery-development/assets) supply project parameters, evidence, ownership, acceptance, regression and release templates.
- [validation](validation) contains repository checks and installation guidance outside the installable skill.

Keep the scripts together. For existing projects follow the [handoff migration steps](skills/msfs-airport-scenery-development/references/tools.md#project-setup-and-sources). Pre-1.2 records also need `material_ids` in the asset register and `permitted_uses` in the evidence ledger. Reconcile actual inputs and grants before filling them. Recheck measurements that used the former linear coordinate approximation.

From the repository root, initialize a fresh planning directory with the following command. Existing projects can reuse the field definitions directly.

```sh
python -B skills/msfs-airport-scenery-development/scripts/init_project.py ../airport-work --mode enhance
```

Choose `new`, `enhance` or `port` by delivery scope. Initialization creates records only. For repeat work, [look up local evidence](skills/msfs-airport-scenery-development/references/survey.md#reuse-local-evidence) and [select regression checks](skills/msfs-airport-scenery-development/references/tools.md#test-selection) from the project's declared dependencies. Run full verification for critical changes, broad impact or release.

Compilation requires a matching MSFS 2024 SDK. Runtime appearance, navigation, performance and interaction require simulator tests. Verify external asset rights independently.
