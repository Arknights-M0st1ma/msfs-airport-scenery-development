# Research and production handoff

Use the same project for separate agents or a continuous job. The Research Agent delivers a production-ready plan, indexed evidence and cleared files. For a research-only request stop there. The Production Agent starts at [intake](#production-intake). Use [rights before use](survey.md#rights-before-use) throughout.

## Plan before collecting

[Initialize once](tools.md#project-setup-and-sources) or adapt the existing project. Set the scope, target date (`epoch`), local authority, site conditions and intended views in [project.json](../assets/project.json). Inventory the site from available plans. Expand [needs.csv](../assets/needs.csv) **before searching**. Split by building, elevation, stand family, distinct surface, service or lighting system whenever one claim cannot settle the design. Keep shared controls across sectors.

- One stable ID per decision. Use `high` for safety, shared geometry or costly rework, `normal` for visible detail and `low` for optional refinements. Collect in that order. Complete every applicable module within scope. Do not defer ordinary detail searches to production.
- Retain each seeded module and kind. Add rows for other needs. Mark genuine exclusions `na` with a reason. Missing evidence is a `gap`. A small strip may lack services. A hub may need separate coverage per terminal, apron and phase.

| Module | Minimum evidence to settle the applicable decision |
|---|---|
| Operations and navigation | Responsible authority's current publications, aerodrome and stand charts, amendments, notices, nav cycle, usable ends, aids and restrictions. Reconcile operator status, closures, operating hours and traffic. |
| Terrain | Dated registered overhead coverage, independent [controls](survey.md#horizontal-control), heights, DEM type, spacing, datum, voids and [seams](survey.md#terrain-handoff). |
| Primary and secondary buildings | Footprints, scale and height constraints. Recent airside, landside and oblique views covering exposed faces, roof, glazing, entrances and signs. Inventory outbuildings, functions and service access. |
| Airfield and markings | Route and stand geometry, stop references, entries and holds. Overhead placement plus low-angle views for pavement materials, joints, color, wear, local glyphs and signs. |
| Jetways and GSX | Fixed interfaces, parked and deployed views where available, stand limits, [eligible fleet](jetways.md#stand-coverage), door evidence, handling, access and push routes. Exclude private profiles without grants. |
| Lighting | Daytime fixture locations, heights and head layouts paired with night views of stands, buildings, signs and approach systems. Distinguish cockpit, exterior and exposure conditions. |
| Environment | Roads, parking, boundaries, vegetation, drainage, vehicles, ground equipment and other props by visible type, scale and location. |
| Materials | Inventory originals first. For external models, textures, fonts or maps record provenance, modification and distribution terms, required credits and an original fallback. |

## Collect once

1. Follow [local reuse and search limits](survey.md#reuse-local-evidence). For each gap screen dates, thumbnails, footprints and angles before fetching the best permitted high-resolution crop or original. Prefer dated, direct, independent views with scale. Reject duplicates, mirrored views, misleading perspective and incompatible construction phases. Stop each search when the decision is supported to the required tolerance or the bounded search yields no useful lead.
2. Check publication **and** applicability against the [issuing authority](sources.md), including revision index, supplements, cancellations and superseding changes. For historical work match the requested period. If only old charts are available or currency remains uncertain, promptly request the effective chart or nav cycle from the user. Bundle other critical gaps such as a missing facade angle with the affected decision and reason. Hold dependent work only.
3. Where terms permit, inspect recent satellite imagery such as Google Earth for layout, footprints, paint and fixtures. Verify acquisition date, offsets, allowed measurement and derivative uses. Viewing access grants no texture or distribution rights.
4. Screen real-site YouTube and other footage of arrivals, departures, cockpit taxi, terminal tours and night operations. Use category `video`, URL and a timed view such as `02:15-02:27 looking west at the gate doors` in `view_or_page`. Record the observed feature in `claim`. Separate filming date from upload date. Save only essential frames when copying is permitted. Avoid full video downloads, bulk scraping and repeated angles.

## One project index

| Project path | Contents |
|---|---|
| `project.json` | Scope, epoch, local basis, completed decisions, blockers and next action. Update `resume` and `open_questions` once. |
| `evidence/needs.csv` | Module, object, decision, priority, kind, status, semicolon-separated evidence IDs, concise usable result with units or limitation, and next action. |
| `evidence/evidence.csv` | [Claim ledger](../assets/evidence.csv). Join by ID. Record category, object, claim, author, URI, access date, capture or publication dates, view/page/timestamp, method, confidence, uncertainty and rights. |
| `evidence/private/` | One permitted local copy per distinct file. Record a ledger-relative path, digest and cache permission. Keep URL-only observations when copying is restricted. |
| `source/airport/` and `source/assets.csv` | Carry verified facility controls and ownership forward. Link observations separately from [actual ingredients](tools.md#project-setup-and-sources). |

Use `current` for official time-sensitive records. Set category to `chart`, `navigation` or `operations`. Record revision and currency check in `method`. Use ISO dates, including `published_date` and inclusive effective bounds. For a genuinely open-ended publication, record the last date explicitly verified with the authority in `verified_through` instead of inventing an expiry. Track supporting photos on a separate `reference` row.

A `reference` need supports observations only. A `material` need requires a verified file and documented `own` or `licensed` authoring rights. Record grants before caching. Recheck each intended action separately.

## Production intake

Before handoff compare the plan against the site inventory, including occluded faces and service areas. Replace seed text. Mark `ready` only after resolving date, scale, reliability, rights and coverage. For `conflict` cite both claims. For either conflict or gap give the missing item and concrete next action. Run the [handoff audit](tools.md#project-setup-and-sources) at the project epoch.

Start with `resume` and audit exceptions. Add `--module lighting` or another module to the handoff command for its verified decisions and linked sources. This skips unrelated file checks. Reuse ready conclusions directly. If workspaces differ, transfer permitted private files separately with relative paths intact and verify the received index. Never publish the private cache. Reopen only affected decisions for changed inputs, a new epoch, material contradictions or critical omissions. Continue independent [production gates](workflow.md#acceptance-gates) while gaps remain.
