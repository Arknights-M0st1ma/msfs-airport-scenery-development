# Handoff and release

## Freeze a candidate

1. Inspect remotes, branch, staged and unstaged work. Where authorized, fetch and compare ancestry and trees without pulling over local edits. Resolve the tested subdirectory and variant before regenerating anything. Preserve the last passing build and rollback instructions.
2. Record the commit, generator inputs, seed, export settings, package ID, GUIDs, dependency versions, simulator, SDK, navigation cycle, test environment and artifact hashes in the [release record](../assets/release.md). Flag any step the snapshot cannot reproduce. Never run an outdated generator over the candidate.
3. Link changes to issues, evidence and pending tests. Verify the merged tree before tagging. Keep restricted inputs out of public history, source archives and logs. Use separate distribution attachments for large artifacts. Confirm authority for each destination and visibility.

## Separate delivery types

| Delivery | Include | Keep out |
|---|---|---|
| Editable source | Original models, parameters, textures, pinned dependencies, permitted inputs and reproducible steps | Restricted evidence, caches, credentials and unlicensed inputs |
| SDK handoff | Active project, package definitions, asset directories, models, bitmap descriptors, build tools, invocation and test plan | Other variants, caches, offline previews, SDK binaries and stale runtime packages |
| Community download | One tested package directory with manifest.json, layout.json and registered runtime contents | Source, helper scripts, outer Packages folder, legacy files, optional GSX files and unrelated documentation |
| Optional service download | Authorized profile and required companion files, matched to the tested scenery and service versions | Copied third-party profiles, packaging tools, private paths and explanatory TXT files |

Collect SDK inputs by allowlist. Restore to a clean directory and repeat dependency checks against the frozen tree. Provide exact relative paths, variant arguments, expected files, simulator launch conditions, error report location and rollback in the developer handoff. Mark an unbuilt handoff as pending compilation.

## Release checks

- [ ] **Identity.** Match the package reference, definition filename, runtime folder, author, version, manifest, layout, optional ContentHistory path and package name. Record old IDs to disable. Scenery and profile versions may differ.
- [ ] **Rename.** List allowed field, path, size, timestamp and total changes first. Compare all other files byte for byte. Distinguish a technical ID from a compiler-generated virtual scenery path. Confirm retained indexes still reach the actual BGL. Rebuild and retest changes to binary links, internal paths or signature constraints.
- [ ] **Community package.** Verify the matching build report, output and [package inventory](tools.md). Check the actual ZIP against staging by path, size, CRC and digest. Apply a separate explicit member allowlist for other distribution formats. Extract to an empty directory. Verify the expected first level, resolved links, conflicting installations, optional dependencies, removal and restore. Record extraction and in-simulator loading separately.
- [ ] **Every attachment.** Compare the [delivery receipts](tools.md#delivery-receipts) against the independent list of required downloads. Check members, versions, sizes and final ZIP hashes including GSX. Removing instructions, changing compression or editing an archive comment invalidates an earlier receipt. Reconcile changes before refreshing checksums. Recheck hosted files after upload.
- [ ] **Rights and privacy.** Check imagery, charts, elevation data, texture channels, fonts, reuse terms, trademarks and liveries. Document permitted derivatives and credits. Keep mandatory notices accessible as required by their licenses. Do not rely on archive comments surviving repacking. Inspect metadata, user paths, debug files, source history and scripts.
- [ ] **Function and recovery.** Review [flight checks](verification.md#simulator-and-flight-checks). Hold acceptance for known loading failures, duplicated operational facilities, lost navigation or unavailable core service. Restore the source backup in isolation, open the assembly and verify textures, external dependencies and the current build entry. Disclose unresolved checks.

## Flightsim.to listing

- Check the [current platform rules](sources.md), account form, category, licensing choices, required metadata, file limits and image constraints. Resolve conflicts against the live form. Do not hard-code old limits.
- Put explanatory material on the **listing page**. Omit README, installation, credits and changelog TXT files from the main and optional downloads. Keep internal checklists and receipts in the review area. Retain required runtime files and legally mandatory notices. Document any exception or replace an asset whose terms cannot be met.
- Prepare short, copy-ready fields for title, verified features, platform, installation, dependencies, optional GSX setup, known issues, credits and changes. Lead with the ICAO code when applicable. Use separate version fields and concise localizations. Include tested compatibility, prior IDs, conflicts and removal steps. Distinguish required dependencies from optional enhancements.
- Supply one independently installable main download. List each optional profile's compatible version, target directory and backup steps. Free distribution still requires permission for third-party work.
- Prefer captures of the final candidate. Keep originals with location, aircraft, weather, time and package hash. Check cover and thumbnail legibility. Select actual gate, taxi, approach, night and distinctive local views where available. Identify external add-ons and label offline renders. Omit outdated or misleading details. Never invent unobserved scenery or lighting.
- Deliver drafts for review. Treat third-party scanning services as external uploads. Submit only when authorized, then record the URL, version, moderation state and downloaded artifact verification. Pending review is a separate state from publication.
