# bigfun-outline-uicons pipeline how-to

**Repo:** https://github.com/kbtbc/bigfun-outline-uicons
**Raw base:** `https://raw.githubusercontent.com/kbtbc/bigfun-outline-uicons/main/`
**Owner:** Kelly Britt (`kbtbc`) / BigFun
**Scope:** Pokémon GO map icons only, UIcons-compatible. Home-only and unreleased species stay out.

This is the operating manual for the pack: what the locked pipeline is, how to run it,
how to verify it, and the traps that were found by measurement so nobody falls into them
twice. It describes what is live on `main` right now.

---

## 1. Goal and non-negotiables

Produce a high-quality, consistent UIcons Pokémon pack for GO maps.

1. Quality and consistency beat speed.
2. Source PokeMiners `Pokemon - 256x256` first. Never upscale 93px, wwm, or TiMXL art
   when a 256 source exists.
3. Never guess mappings, borrow inferior art, or invent substitutes. Investigate from
   source (game master protos, files on disk). Ask Kelly only when actually stuck.
4. One locked whole-set pipeline, proved on a mixed golden sheet, before any full rebuild.
5. The pack is not fixed until the rebuild is on `main`.
6. QA shows the full uncropped 256 canvas, light and dark, plus 3x inner joins and
   map-size (~40 to 50 px). Never cropped sheets.
7. UIcons PNG naming and per-folder `index.json` are mandatory. `0.png` placeholders stay
   unmatched. No WebP replacement on `main`; the lossless WebP variant lives only on the
   `webp` branch.

## 2. Repo layout

| Path | What |
|---|---|
| `pokemon/` ... `raid/` etc. | The pack. UIcons folders, PNG + `index.json` each. |
| `index.js` | Regenerates every `index.json` (`node -e "require('./index').update()"`). Skips dotdirs, `node_modules`, `docs`, `tools`. |
| `tools/` | The whole pipeline. Not indexed, not part of the pack. |
| `docs/PIPELINE-HOWTO.md` | This guide. |
| `docs/qa/sheets/` | Committed QA sheets for the current lock. |
| `.github/workflows/pokeminers-weekly.yml` | Weekly new-Pokemon watcher: opens a PR and merges it itself when the audits and icon checks pass (§10). |
| `.github/workflows/sync-webp.yml` | Rebuilds and force-pushes the `webp` branch whenever icons change on `main`. |

### Tools

| Script | Purpose |
|---|---|
| `tools/rebuild_pokemon_256.py` | The locked rebuild. All production constants live here. |
| `tools/enhance_all.py` | Source indexing, `resolve_pokemon`, `enhance_rgba`. Vendored here; do not use the old `kbtbc/wwm-outline-uicons/scripts/enhance_all.py`. |
| `tools/_paths.py` | Shared path defaults, overridable by env. |
| `tools/golden.txt` | The 17-icon golden set. |
| `tools/fetch_golden_sources.py` | Pulls golden-set sources from PokeMiners without guessing paths. |
| `tools/qa_sheets.py` | Golden sheets (map size, canvas, 3x joins) plus INV-1 and INV-3 invariants. |
| `tools/check_wing_zone.py` | Asserts the distance-protected wing zone is byte-identical between two builds. |
| `tools/verify_pokemon_256.py` | Canvas, fill, and pad spot checks. |
| `tools/check_new_pokemon.py` | Weekly watcher core: finds newly released art the pack lacks. |
| `tools/audit_coverage.py` | Master-walk audit: every master form, costume, gender variant, and shiny either has a pack file or is explained. Run after resolver changes and alongside the watcher. |
| `tools/audit_sources.py` | Source-exhaustive audit (the reverse direction): every PokeMiners 256 file must be used by some pack file or explained. Catches art that rides no master field: Gigantamax and Urshifu bread modes, Primal. Fails on REAL-GAP. Sorts what it cannot name into legacy-slot, reviewed (`tools/audit-reviewed.json`) and unmapped; only unmapped needs a person. |
| `tools/sync_resolve.py` | Resolve-drift guard. `tools/resolve-manifest.json` records the source each pack file was built from; this rebuilds any file whose resolution changed. Closes the base-copy hole: a form registered in the master before its art ships (Pikachu Glass Helmet 2026) gets upgraded to real art automatically the week PokeMiners exports it. |
| `tools/check_public_contract.py` | README, `package.json`, root `index.json` sanity (no `.git` key, UIcons folder set). |
| `tools/check_pr_icons.py` | Structural gate on the weekly update commit: no deleted or renamed files, only the staged paths, every new or replaced icon 256x256, not blank, pad >= 5, fill <= 246/256. Catches a broken build, not ugly art. |
| `tools/normalize_rewards.py` | Reward icon size normalization (§6.7). Idempotent; run after adding reward icons. |
| `tools/export_webp.py` | Re-encodes every pack PNG as lossless WebP in place. Only for the `webp` branch; run by `sync-webp.yml`. |
| `tools/webp_readme.py` | Swaps the README raw-URL block for the `webp` branch. Run by `sync-webp.yml`. |

### Environment

| Var | Meaning | Default |
|---|---|---|
| `POGO_ASSETS` | PokeMiners clone root (contains `Images/`) | `/workspace/pogo_assets` |
| `MASTER_JSON` | Game master (WatWowMap Masterfile-Generator `master-latest.json`) | `/workspace/master-latest.json` |
| `BIGFUN_OUT` | Output folder | repo `pokemon/` |
| `BIGFUN_WORKERS` | Rebuild processes | 4 |
| `BIGFUN_AA_IN` | Inner AA ramp px. Locked default 1.25; `0` reproduces the 42cc026 B1 pack | 1.25 |
| `BIGFUN_POCKET_FILL` | Enclosed-pocket rule. Locked default 1; `0` reproduces 42cc026 | 1 |

## 3. Locked constants

Production constants in `tools/rebuild_pokemon_256.py`. Do not change any of these
except through a new mixed-sheet lock with Kelly.

```text
CANVAS       = 256     # square, contain-fit, aspect preserved
STROKE_PX    = 5.0     # outer ring width
AA_OUT       = 1.35    # soft fade outside the ring
CUT_PX       = 1.0     # B1: harden body alpha within this distance of the opaque core
SIL_THR      = 20      # silhouette / mid-alpha keep threshold (alpha > 20)
SOLID_THR    = 128     # opaque core threshold (alpha >= 128)
STROKE_SAFE  = 5       # minimum empty pad after stroke; smoke may still hit the edge
SMOKE_SCALE  = 1.12    # shadow_icon size vs canvas
AA_IN        = 1.25    # inner join ramp (locked 2026-09-04)
POCKET_FILL  = 1       # enclosed faint-art pockets keep source alpha (locked 2026-09-04)
```

The saturation punch in `enhance_rgba` is intentional and equally locked.

## 4. UIcons filename grammar

```text
{dex}[_b{bread}][_e{evo}][_f{form}][_c{costume}][_g{gender}][_a{alignment}][_s].png
```

| File | Meaning |
|---|---|
| `25.png` / `25_s.png` | Pikachu, shiny |
| `25_a1.png` / `25_a2.png` | Shadow, Purified |
| `6_e2.png` / `6_e3.png` | Mega X, Mega Y (proto temp-evo ids; `_e1` = plain Mega, kept as an X compatibility copy on dual-mega species) |
| `382_e4.png` | Primal Kyogre (temp-evo id 4) |
| `12_b2.png` | Gigantamax Butterfree (bread id 2; `_b1` Dynamax uses base art by design) |
| `892_b2.png` / `892_b3.png` | Urshifu single / rapid strike GMAX (source tokens `BREAD_DOUGH_MODE` / `_2`, hue-matched against wwm) |
| `555_f139.png` | Darmanitan Zen (form id 139) |
| `201_f1.png` | Unown A |
| `415_g2.png` | Combee female |

Evolution and bread ids come from the game protos (maps send them raw through
uicons.js): e1 Mega, e2 Mega X, e3 Mega Y, e4 Primal; b1 Dynamax, b2
Gigantamax, b3 second GMAX style (Urshifu only). Do not renumber from pack
conventions: wwm ships X/Y at e1/e2 and lacks e3 entirely, which is a trap.

Alignment variants share body art with the base name; the aura is applied in `process()`.

## 5. Source resolution

Implemented in `enhance_all.resolve_pokemon`. Order:

1. Parse the UIcons name into dex, form, costume, evo, gender, shiny, alignment.
2. Build form tokens from the game master proto first (`UNOWN_A`, `DARMANITAN_ZEN`),
   then aliases.
3. Prefer numbered `Pokemon - 256x256`: `pokemon_icon_{ddd}_{form}_{costume}[_shiny].png`.
   The numbered base `_00` file is only a candidate when **no** form and no female
   variant was requested. This is load-bearing: species with both a numbered base and
   Addressable form art (Spinda patterns, Hisuians, goggles Charmander) or Addressable
   `.g2` art (female Eevee) silently got base art before the 2026-09-05 fix.
4. Else 256 Addressable: `pm{dex}[.f{PROTO}][.c{N}][.g2][.s].icon.png` under
   `Pokemon - 256x256/Addressable Assets/`. Contain-fit may scale this art up.
5. Never fall back to low-res sources when either 256 source exists.

**A form must never silently resolve to the default species art.** The resolver
returns a miss for a form request with no art of its own. Since 2026-09-05 every
non-default master form still ships a file (maps can tell Spinda patterns and
Scatterbug regions apart): forms with their own art build from it, forms without
build as **explicit base-art copies** through `worker(name, key={dex}.png)`. The
copy is deliberate and keyed on the base name; nothing resolves silently.

Female art lives in three places, all covered: the numbered `_01` slot (older
gens), bare Addressable `.g2` (Frillish, Meowstic, Pyroar, Eevee line), and
form/costume+`.g2` combos (costume Pikachu). ReactMap and Diadem request
`_g2` names through uicons.js; missing files fall back to base, so a shipped
`_g2` is strictly additive.

### Confirmed form mappings

| Family | Mapping |
|---|---|
| Unown 201 | A to E are `201_f1` to `201_f5`, **F is `201.png`** (no `_f6`), G to Z are `201_f7` to `201_f26`, `!` is `201_f27`, `?` is `201_f28` |
| Burmy 412 / Wormadam 413 | Plant is the base file; Sandy `412_f119` / `413_f88`; Trash `412_f120` / `413_f89`. Master "Normal" aliases like `413_f1709` are covered by the base file |
| Darmanitan 555 | Zen `555_f139`, Galarian `555_f2342`, Galarian Zen `555_f2343` |
| Kyurem 646 | Black `646_f147`, White `646_f148` |
| Genesect 649 | Shock `649_f594`, Burn `649_f595`, Chill `649_f596`, Douse `649_f597` |
| Squawkabilly 931 | Plumage forms from 256 Addressable, never 93px upscale |

Note: some Addressable sources carry no form suffix at all (`pm742.icon.png`,
`pm743.icon.png`). Other multi-form families follow the same proto to `_f{id}` pattern
through the game master.

## 6. The pipeline, stage by stage

Stack: Python 3, Pillow, NumPy. The Euclidean distance transform (EDT) is pure NumPy,
Felzenszwalb-Huttenlocher two-pass, no SciPy. Parallel rebuild via `ProcessPoolExecutor`.

### 6.1 Crop and contain-fit

PokeMiners 256 sprites carry a near-invisible 1-alpha halo. `getbbox()` on raw alpha
returns nearly the full frame, which shipped tiny sprites with huge-looking borders.
**Always crop and measure on `alpha > 20`.**

```text
target = CANVAS - 2*(STROKE_PX + AA_OUT + STROKE_SAFE)
scale  = min(target/w, target/h)      # contain-fit, LANCZOS, upscales small art too
```

### 6.2 Enhance

`enhance_rgba` applies the saturation and clarity punch on the RGBA sprite before any
stroke work.

### 6.3 Masks and the pocket rule

```text
sil   = alpha > SIL_THR      # silhouette, includes translucent wings
solid = alpha >= SOLID_THR   # opaque core
```

With `POCKET_FILL=1` the background is defined by connectivity, not by threshold alone:
a flood fill from the canvas border marks the true outside. The outer ring only draws
there. An enclosed sub-threshold pocket that contains faint art (alpha 2 to `SIL_THR`,
the Solosis gel class) keeps the source's faint alpha and gets no ring. A truly empty
enclosed hole still gets the ring. Open gaps such as wing lattices connect to the border
and behave exactly as before.

Why: Solosis has an 857 px pocket of alpha 4 to 20 gel fully enclosed inside the
silhouette. Threshold-only logic classified it as background and drew outline scribbles
inside the face. Morphological closing cannot fix this (radius 2 cannot span the pocket;
larger radii and Gaussian silhouettes blur the icon through the stroke-safe rescale or
re-render wing lattices).

### 6.4 Outer stroke

Rounded EDT expansion, never a square `MaxFilter` dilate (blocky tips):

```text
ring: 0 < dist_outside(sil) <= STROKE_PX          -> black, alpha 255
band: STROKE_PX < dist <= STROKE_PX + AA_OUT      -> alpha fades 255 to 0
```

plus a light Gaussian (~0.45) on the stroke alpha, stroke RGB forced pure black, and
`scrub_white_only` afterwards for stray bright fringe pixels (it only touches neutral
low-luminance stroke neighborhoods, never colored wing pixels).

**The stroke is an outer ring only, plus a tiny underlap under the opaque core.** Never
fill black under the whole silhouette: translucent wings composite against it and turn
muddy black.

### 6.5 Body alpha: B1 plus the locked inner AA

B1 (the wing-keep rule): harden body alpha to 255 within `CUT_PX` of the opaque core;
keep the source's mid-alpha everywhere beyond. This preserves translucent wings (Yanma,
Yanmega, Combee, Beedrill, Cutiefly, Ribombee) while keeping the core edge solid.

`AA_IN=1.25` (locked) smooths the stair-stepped inner join between body and ring:

- A signed-distance ramp raises body alpha near the core boundary so the inner edge
  resolves with sub-pixel coverage instead of a hard staircase.
- The stroke layer gets an opaque black backing under the ramp zone, so the ramp always
  blends into black, never into the map tile. **Total alpha stays 255 across the join at
  any tile color; no white hairline can form by construction.**
- Both the ramp and its backing are gated on distance to the opaque core AND distance to
  the silhouette edge. Interior boundaries (Solosis nucleus), fine details (Farfetch'd),
  and wing membranes stay exact B1 / source alpha. The affected zone is a band of about
  2 px at the outer body edge.

### 6.6 Stroke-safe pad

After cropping back to 256, `ensure_stroke_safe` rescales and recenters if any content
margin at `alpha > 20` is under `STROKE_SAFE`. Smoke is exempt and may touch the edge.

### 6.7 Reward icon normalization

Reward icons inherited Niantic's inconsistent source padding (Poke Ball filled 99%
of canvas, Great/Ultra 84%), which renders as visibly different sizes at equal
marker size. Locked 2026-09-06, applied by `tools/normalize_rewards.py`:
`reward/item`, `candy`, `xl_candy`, `pokecoin` contain-fit to **0.85** max-extent
(round objects read optically larger, and stacked-amount variants need edge room);
`reward/mega_resource`, `stardust`, `experience` to **0.99**. The tool is
idempotent (skips files within 0.02 of target) and measures the content box at
`alpha > 2`, not the pipeline's 20, because faint item glows drift below 20 after
a resize and would otherwise re-trigger on every run. Run it after adding any new
reward icons. Do not normalize `gym` (size encodes trainer occupancy), `weather`
(intentional composition), `raid/egg` (glow auras inflate the bbox), or `misc`
(heterogeneous symbols).

### 6.8 Shadow and Purified

`_a1`: purple body wash (lerp toward `(95, 30, 160)`, ~0.22 strength, right-biased),
then the normal stroke pipeline, then PokeMiners `Rocket/shadow_icon.png` composited
**on top, last**, at `SMOKE_SCALE=1.12`, opacity ~0.95, offset slightly right and up.
Never copy wwm's baked `_a1`.

`_a2`: same body pipeline, no smoke.

## 7. Traps, all found by measurement

Each of these was tried or shipped and failed. Do not repeat them.

1. **Alpha-only wing gates black out wings.** A `smoothstep` gate on source alpha
   evaluates to 0.63 at typical wing alpha 0.4 and lays 63% black under the membrane.
   The opaque core's own AA fringe and a wing pixel can carry identical alpha; no
   function of alpha alone separates them. Gate on distance, always.
2. **Black under the whole silhouette kills wings** (composites them to near-black).
   Ring plus tiny core underlap only.
3. **Soft AA on both sides of the ring leaves a white inner hairline.** Soft outer only;
   the inner side needs opaque black underneath it (that is what the AA_IN backing is).
4. **An unbacked inner ramp reintroduces the hairline.** `body_A < 255` over
   `stroke_A < 255` means total alpha under 255 and the tile shows through. The ramp
   must sit on the signed-DF black backing.
5. **Raw `getbbox()` crops on the 1-alpha halo** and ships tiny sprites. Crop at
   `alpha > 20`.
6. **The smoke hides clipped Pokémon from size checks.** `193_a1` measured fill 0.98
   while carrying the same chopped Yanma as the 0.46-fill base icon. Measure `_a1` size
   on the opaque extent, never the silhouette bbox.
7. **Silent form fallback ships duplicate art under form names.** Only build a form file
   when its resolved source differs from the base resolve.
8. **Cropped QA sheets hide the pad** and make healthy tips look clipped. Full canvas
   always.
9. **Upscaling TiMXL 93px to 256 for comparisons makes it look soft** and flatters us.
   Compare at map size and at native, side by side.
10. **Iterating on one species regresses others.** Prove every pipeline change on the
    mixed golden sheet before rebuilding anything.
11. **Prose cannot fail a build.** The wing chop was documented and still shipped.
    Invariants below are the guard.
12. **`$?` after a pipe is the last command's exit code, not the first.** The weekly
    workflow ran `python tools/check_new_pokemon.py --build | tee check-report.txt` and then
    read `code=$?`. Actions runs `bash -e` with no `pipefail`, so `$?` was `tee`'s 0 and
    Python's exit code 2 ("found new icons") never reached the script. From the 2026-09-21
    run on, every run that found something built the icons, skipped the PR step, and
    discarded them: 108 icons (Machamp Wildarea 2026, Bramblin, Brambleghast, Minior) went
    undelivered for weeks. Read `${PIPESTATUS[0]}` immediately after the pipeline.
13. **A `*.json` glob in `git add` also matches ignored `.cache/*.json`**, and git refuses
    the whole command (exit 1). That step had never run before, because trap 12 skipped it.
    Stage explicit paths only: `pokemon`, `index.json`, `tools/resolve-manifest.json`.
14. **A dispatched run can sit `queued` with zero jobs and refuse to cancel or delete**
    (HTTP 409 on force-cancel, 403 on delete). GitHub gave no reason and its status page
    showed no incident. On 2026-11-16 the workflow file was renamed, and the first dispatch
    under the new name started within seconds; that is why the watcher file is now
    `pokeminers-weekly.yml`. The cause was not established. The three stuck runs of the old
    name remain as orphans.
15. **A green weekly run is not proof of delivery.** Ten weekly runs reported success
    while, from 2026-09-21, delivering nothing. Check that a PR exists after any run whose
    log says `new icons built`.
16. **A merge made with the job's own token does not start `sync-webp`.** GitHub does not
    run push-triggered workflows for pushes made with `GITHUB_TOKEN`. The weekly job
    therefore starts `sync-webp.yml` itself (`gh workflow run`, needs `actions: write`)
    and fails if no dispatched run appears within two minutes. Without that step the PNG
    pack would update and the `webp` branch, which the maps read, would not.

## 8. QA and invariants

### Golden set

`tools/golden.txt`, 17 icons: sharp tips (25, 28), translucent wings (15, 193, 415,
469, 742, 743), gel translucency (577), multi-form (555_f139, 649, 931), Shadow (25_a1,
83_a1), shiny (25_s), plus 555 and 83 controls.

### Procedure for any pipeline change

1. Fetch sources: `python tools/fetch_golden_sources.py` (uses GitHub tree listings,
   no guessed paths), or a sparse clone of PokeMiners (see §9).
2. Build the golden set to a scratch folder (`BIGFUN_OUT`), flags as intended.
3. `python tools/qa_sheets.py`: renders map-size light/dark, canvas-256 light/dark, and
   3x nearest inner-join sheets, and prints the invariants:
   - **INV-1**: mid-alpha pixel count at least 60% of the source's (wings survived).
   - **INV-3**: mean hue of translucent regions within 10 degrees of source (wings kept
     their color; measured on a consistent mask to avoid sampling artifacts).
4. `python tools/check_wing_zone.py old_dir new_dir`: wing-zone pixels (far from the
   opaque core, mid-alpha) must be byte-identical when the change should not touch wings.
5. Hairline check: composite on white, radial luma profile inward across the join must
   ramp monotonically from body to stroke floor with alpha 1.0 throughout the join band.
6. Kelly reviews the sheets. Only then rebuild the full set.

### Full-set checks after a rebuild

- Count: 18,161 files, `ok=18,156 skip=5 err=0` (the 5 are the `0.png` placeholder family).
- Every output exactly 256x256.
- Fill 0.93 to 0.96 and pad >= 5 on spot dexes (`tools/verify_pokemon_256.py`); `_a1`
  measured on opaque extent.
- `node -e "require('./index').update()"` if any filenames were added or removed;
  root `index.json` must not contain `.git` or `tools`.
- `python tools/check_public_contract.py` before pushing.

## 9. Running a rebuild

```powershell
# sources (sparse clone, ~150 MB)
git clone --depth 1 --filter=blob:none --sparse https://github.com/PokeMiners/pogo_assets .cache/pogo_assets
cd .cache/pogo_assets; git sparse-checkout set "Images/Pokemon - 256x256" "Images/Rocket"; cd ../..
curl -o .cache/master-latest.json https://raw.githubusercontent.com/WatWowMap/Masterfile-Generator/master/master-latest.json

$env:POGO_ASSETS = "$PWD\.cache\pogo_assets"
$env:MASTER_JSON = "$PWD\.cache\master-latest.json"
$env:BIGFUN_WORKERS = "12"

# full pack (~30 min at 12 workers)
python tools/rebuild_pokemon_256.py

# specific dexes
python tools/rebuild_pokemon_256.py 193,415,469
```

The rebuild iterates the existing filenames in `pokemon/`, so it never invents names and
never drops files. Icons whose source does not resolve are skipped and left untouched.

## 10. Weekly PokeMiners watcher

`.github/workflows/pokeminers-weekly.yml` runs Monday 09:00 UTC and on manual dispatch:
sparse-clones PokeMiners, fetches the game master, runs
`tools/check_new_pokemon.py --build` and `tools/sync_resolve.py --build`, runs the
audits, regenerates `index.json`, **opens a pull request** with the report, and
**merges it by itself when every gate passes** (below). Added 2026-12-24 after five
weekly PRs sat unmerged for a month.

The watcher builds names by §5 rules: the species or form must be in the game master
and the species must have GO art. Forms with their own art build from it; forms
without build as explicit base-art copies. It also detects new female art (numbered
`_01` and bare Addressable `.g2`). New names get the full family: base, `_s`, `_a1`,
`_a1_s`, `_a2`, `_a2_s`, with every shiny variant gated on shiny source art
resolving. The workflow then runs `tools/audit_coverage.py` and appends the report,
which also catches form/costume+female combos the watcher does not scan. Anything
that errors lands in a NEEDS-REVIEW list in the PR body for a human.

### Auto-merge gates

The PR merges only when all four pass; otherwise it stays open and assigned to
@kbtbc with a comment saying which gate failed, and the run turns red so GitHub emails
the failure.

1. `tools/audit_coverage.py --strict` exits 0: all seven categories (MISSING-FORM,
   NOART-FORM, MISSING-COSTUME, MISSING-GENDER, MISSING-SHINY, WRONG-ART, NEEDS-MAPPING)
   are 0. They were all 0 on 2026-12-21, so any non-zero is new and needs a person.
2. `tools/audit_sources.py` exits 0 (REAL-GAP 0). Its unmapped list (3 Xerneas files
   today) does not block a merge.
3. `tools/check_pr_icons.py` passes on the update commit (see the tools table). Pad and
   fill limits are the extremes of the shipped pack: 18,941 of 18,941 files had pad >= 5
   and fill <= 0.9609375. The lower band 0.93 to 0.96 is not a gate; 399 shipped icons
   sit below 0.93.
4. `tools/check_public_contract.py` passes.

These catch a broken build or a missing variant. They do not look at the art, so a
merged icon can still be ugly. To undo a merge: revert it on `main`; `sync-webp` rebuilds
`webp` on the revert.

After the merge the job closes older open `pokeminers-update-*` PRs as superseded (each
update PR contains everything older ones had, because the build always starts from
`main`), deletes their branches, and starts `sync-webp.yml` (trap 16).

Switches: repository variable `AUTO_MERGE` = `no` turns merging off (PRs open as before).
Manual dispatch has `merge` (true/false) and `base`; a `base` other than `main` is a
rehearsal that merges there and never starts the webp rebuild. Rehearsed 2026-12-24 by
deleting the six Clodsire `980_f3371` icons from a throwaway branch: the job rebuilt
them, passed every gate, opened and merged PR #9 into that branch, and left `webp`
alone.

### Reading the audits

`audit_sources.py` (REAL-GAP) and `audit_coverage.py` (MISSING-GENDER) list names that exist as PokeMiners
art but not in the pack, mainly form+female combos and Gigantamax or Primal bread modes,
which the watcher does not scan. Read that report in each PR and build the gaps by hand
through `rebuild_pokemon_256.worker` as the full family (base, `_s`, `_a1`, `_a1_s`, `_a2`,
`_a2_s`), then confirm both audits read 0. This closed 5 names (30 icons) on 2026-11-17:
Pikachu `25_f3376_g2` and `25_f3379_g2`, Zubat `41_f3362_g2`, Golbat `42_f3363_g2`, and
Duraludon `884_b2`.

`audit_sources.py` sorts the source files it cannot name into three groups instead of one
long list. **Legacy numbered slots** (`pokemon_icon_DDD_FF`, FF 11 or higher) are older
renders of forms the pack already ships: they count as covered when a species has no
more distinct slots than real-art pack forms plus the default form, and a slot with a
costume id needs that costume in the pack. This held exactly for the 25 multi-form
species on 2026-11-17 (slots = real-art forms + 1). **Reviewed** files are listed in
`tools/audit-reviewed.json` after someone compared them by image: 56 legacy event
costume files (2019-2021 `pmNNNN` names) and 2 `pm479.f.*` duplicates of base Rotom.
Anything else is **unmapped** and needs a decision. On 2026-11-17 that was 3 files, the
Xerneas `pokemon_icon_716_00_old` set: unused rainbow-antlered art, while `716_f2650`
(Xerneas Active) is a copy of the base art. Whether that art is Active art is not
settled. Add a file to `audit-reviewed.json` only after comparing it by image; the audit
prints any listed file that is no longer an orphan so stale entries get removed.

The PR assigns @kbtbc, which matters only when a gate holds it. A merge, by the job or
by hand, leads to `.github/workflows/sync-webp.yml`, which runs on a push to `main` (any `.png`,
`index.json`, `index.js`, or `README.md` change), rebuilds the `webp` branch from
scratch (`tools/webp_readme.py` swaps the README raw-URL block, `tools/export_webp.py`
re-encodes every PNG losslessly, `index.js` reindexes) and force-pushes it. Never
commit to `webp` directly; it is a derived artifact and every sync overwrites it.

## 11. Device cache extraction (Android)

Proven 2026-09-05: icons can be harvested from a phone before PokeMiners publishes,
or to verify a texture at the source. The 78 icons pulled this way matched
PokeMiners' copies pixel-for-pixel within one encoder rounding step, so this route
is trustworthy when it is the only one available.

Requirements: any phone on **Android 10 or older** (Android 11+ locks
`/sdcard/Android/data`; root would then be needed and GO blocks rooted devices),
Pokémon GO installed and logged in, USB debugging on, `adb`, `pip install UnityPy`.

1. Snapshot the bundle cache:
   `adb shell ls /sdcard/Android/data/com.nianticlabs.pokemongo/files/UnityCache/Shared/ > before.txt`
2. On the phone, render the target sprite. The Pokédex form/costume gallery is the
   reliable trigger: every icon shown on screen downloads its bundle.
3. Diff the listing against `before.txt`; each new directory is one bundle
   (names are opaque hashes, so the timestamp diff is the only reliable mapping).
4. `adb pull` the new directories and load each `__data` file with UnityPy. Icon
   textures are `Texture2D`/`Sprite` objects named in PokeMiners' Addressable
   convention (`pm25.fVISOR_2026.g2.s.icon`), 256x256, ready for the source tree.

The live asset catalogs sit next to the cache in
`files/com.unity.addressables/` (`catalog_pkmn` variant carries every Pokémon
bundle name). The CDN base URL is server-issued per session and never touches
disk, so direct downloads are not possible; the render-then-pull loop is the way.
A decrypted app bundle (IPA/APK) contains no Pokémon icons: only local UI bundles
and the il2cpp metadata (useful to confirm which form enums a client knows).

## 12. Positioning and community

History, for honest promo copy: WhiteWillem's outline pack died with his repos. TiMXL73
restored that lane from the same 93px-era art. This pack is the maintained PokeMiners
improvement: native 256 sources, square canvas, real `shadow_icon` smoke on `_a1`,
translucent wings preserved, consistent outline.

Kelly posts as **BigFun**. Drafts stay short, friendly, honest, and never roast TiMXL or
Luke. Do not post to Discord unless Kelly asks.

Credits: PokeMiners, WatWowMap/wwm-uicons, UIcons (nileplumb / jms412 as checklist),
Mygod, whitewillem.

## 13. Change policy

- Locked constants (§3) change only through a new golden-sheet lock approved by Kelly.
- Any join or stroke change must pass §8 before a full rebuild.
- README, GitHub description, and `package.json` must always match what is on `main`.
- This guide describes the current pipeline. Keep it current; keep discovered methods
  and measured traps; do not let it grow back into a diary.
