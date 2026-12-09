# Pipeline Issues & Fixes Log

Living log of pipeline/config issues investigated on this project, their root
causes, and what was done about them. Append new entries at the top. See
[team/ROSTER.md](../team/ROSTER.md) for who's who — technical entries below
were investigated as [Tom](../team/tom.md); staffing/policy calls are flagged
for [Vikki](../team/vikki.md).

---

## 2026-12-08 — Score folders per Score record (+ Step folders); empty schema folders tracked; film configs

**Requested by:** Adam (via Vikki). **Confirmed working live by Adam, 2026-12-08.**

- **Score (CustomEntity01), episodic layout:** `Audio/Score/<Episode>/<Score>/<Step>`.
  New schema `Audio/Score/episode/score.yml` (filter: the Score's Episode
  field `sg_episode` = the parent Episode) and `score/step.yml` (Step short
  names: MSK, RCD, MIX, MST, only for Steps with Tasks on that Score);
  templates `Score` key, `score_entity_root`, `score_step_root`; Create
  Folders added to the Score menu. Running Create Folders on an Episode also
  builds its Scores' folders. A Score with no Episode gets no folder, by
  design. Existing Pro Tools sessions directly in `Audio/Score/<Episode>`
  were left where they are.
- **Empty schema folders were never in git** (git doesn't store empty
  folders): 30 folders such as `publish/<software>/step`, `review/step`,
  `Audio/Score/episode` and `SoundFX/Downloaded` existed only on LPG's disk,
  so the template and every show built from it lacked them and Create
  Folders never made them there. Fixed with `placeholder` files (Toolkit
  ignores that name), commit 9ed388c, merged to all 9 episodic shows.
- **Film/shorts configs:** marked (film master) and deadfamilybusiness were
  rebuilt from the episodic template plus one film commit:
  `Seq/<Seq>/<Shot>` (no Episode level) and `Audio/Score/<Score>/<Step>`.
  Their config folders are local only (`show` branch); the old stock
  configs are kept as `config.bak-stock-20261208`.
- **Housekeeping:** stray copies of `episode.yml` (a schema file) were removed
  from 8 projects' `S:\Projects\<show>\Audio\Score` folders. The GitHub
  default branch for both repos is now `master` (learntopaintgood's `main`
  was renamed to `master`).

---

## 2026-12-08 — PitchDecks (CustomEntity11) integration + Desktop Publisher files Scripts/PitchDecks

**Requested by:** Adam (via Vikki). New ShotGrid entity "PitchDeck"
(CustomEntity11; Steps Outline, Treatment, ConceptArt, Deck) gets the same
Desktop integration as Scripts: Create Folders, Publish, show in filesystem.
**Confirmed working live by Adam, 2026-12-08.**

**What was built:**
- Schema `PreProduction/PitchDecks/{code}` (Adam), `templates.yml` keys
  `PitchDeck`, `PitchDeckStep`, `pitchdeck_extension`, templates
  `pitchdeck_entity_root`, `pitchdeck_publish`
  (`{code}_{PitchDeck}_{PitchDeckStep}_v###.ext`, e.g.
  `LPG_PitchDeck001_Treatment_v001.docx`) and `pitchdeck_conceptart_publish`
  (adds a `{name}` tag, ConceptArt only, e.g.
  `LPG_PitchDeck001_ConceptArt_dragonSketch_v001.jpg`).
- `pick_environment.py` routes CustomEntity11 to new `pitchdeck` /
  `pitchdeck_step` environments; `tk-shotgun.yml` menus.
- Types: pdf, pptx, key, indd, docx, doc, rtf, txt, jpg, jpeg, png, all on
  every Step.
- New hook `config/hooks/tk-multi-publish2/publish_file_entity_templates.py`
  plus an `Entity Publish Templates` setting (entity type -> extension ->
  template, optional `by_step`) on `settings.tk-multi-publish2.standalone`
  and the Script/PitchDeck web-menu blocks (shared YAML anchors).

**Issues found and fixed along the way:**
1. **The Desktop Publish button never used the Scripts settings.** It runs
   `settings.tk-multi-publish2.standalone`; the per-entity block only applied
   from the ShotGrid web right-click menu. All 36 Script publishes of
   2026-09-14 were registered in place under their original names (types
   "Fdx File"/"PDF"), and no Script folders were ever registered. The new
   hook makes both routes file Scripts and PitchDecks into their templates.
2. **`{Step}` can't resolve for Scripts/PitchDecks.** tk-core fills `{Step}`
   only from a Step folder in the path cache, and these layouts have none.
   Fixed with Step-entity keys (`ScriptStep`, `PitchDeckStep`, read from
   `Step.code`); `script_publish` is now `{Script}_{ScriptStep}_v###.ext`.
3. **Overwrite risk in the stock publisher.** It only versions up when name
   AND path match, and the name comes from the source filename, so two
   differently named files on one Task would both have landed on v001. The
   hook uses a stable publish name per entity + Step (+ name tag) and also
   versions up past files already on disk.
4. **ConceptArt name tag** comes from the source filename (version token
   stripped, letters/digits, camelCase). If nothing usable is left (e.g.
   `___.png`), validation fails and asks for a rename (Adam's call: fail
   rather than skip).

**Note:** Scripts publishes from now on are copied and renamed into
`PreProduction/Scripts/{Script}/`, not registered in place. The 36 earlier
publishes were left as they are.

---

## 2026-11-05 — Episodic template: Illustrator framework patch, scripted refresh, update path

**Requested by:** Adam (approved, via Vikki). Goal: a project made with
Advanced Project Setup from `lpg-episodic-template` (branch `master`)
behaves exactly like this one.

- **LPG-specific value audit (config/):** clean. The only per-project values
  are the identity files (`core/pipeline_configuration.yml`,
  `install_location.yml`, `roots.yml`), which the wizard rewrites for every
  new project (confirmed in tk-core `setup_project_core.py`). No hardcoded
  project names/ids, no paths into `S:\Projects\learntopaintgood`, nothing
  per-show baked into the schema. Site-level dependencies (same for every
  show on this site): CustomEntity01/02/04/09, `HumanUser.sg_sg_os_logins`,
  `shotgun.yml` host, Software entities (Nuke Indie args live there).
- **Illustrator / tk-framework-adobe:** the 6375e10 patch lived in
  `install/app_store/...`, which the template never carries. It's now a
  local git repo, `S:\Pipeline\tk_TOOLS\tk_framework_adobe` (tags `v1.2.11`
  stock, `v1.2.11-sb.1` patched). The patch now also carries the
  `constants.js` `ILST` entry and `.debug` ports that the 2026-08-17 work
  only ever applied to one machine's deployed CEP extension.
  `frameworks.yml` uses a `path` descriptor to it (d7029c0). Photoshop,
  After Effects and Illustrator resolve it in all envs (Toolkit load
  check). **Caveat:** Adobe CEP deploys the signed `.zxp`, which is still
  stock, so an Illustrator machine still needs the deployed extension
  hand-patched once (+ `PlayerDebugMode`). The deployed copy on ZENBOX (this
  machine) is not patched today. Photoshop/AE deployment is unchanged.
- **`tools/refresh_template.ps1`:** replaces the README's manual recipe:
  refuses on uncommitted `config/` changes, runs the subtree split, merges
  into the template's `master`, checks the root layout, prints a summary.
  It only pushes with `-Push`. The LPG remote needs
  `--upload-pack="git -c safe.directory=* upload-pack"` because of the
  share's ownership mismatch (built into the script).
- **Template refreshed** to LPG d7029c0 (merge `cc02111`). Not pushed.
- **How existing shows update** (open question from 2026-09-09, closed):
  the wizard `git clone`s the template into `<show>\config` (detached HEAD,
  `origin` = GitHub) and keeps no other link. Updating means running fetch +
  merge in that folder while keeping the show's identity files. Recipe is in
  the template README, and was dry-run on a copy of `shanghaid`.

---

## 2026-11-05 — Nuke 17.1v3 upgrade, compatibility popup off, Mac storage root fix

**Requested by:** Adam (approved batch, via Vikki). Changes are uncommitted
in the working tree for Adam's review.

### Nuke 17.1v3

- `config/env/includes/software_paths.yml` — `path.windows.nuke` →
  `C:\Program Files\Nuke17.1v3\Nuke17.1.exe` (verified on disk; Nuke 16.0v8
  is no longer installed on this machine). Mac/Linux Nuke paths left as-is
  and commented as stale (unverified; Mac deferred).
- **Where the Desktop icon really comes from:** `settings.tk-multi-launchapp.nuke`
  (the block carrying `--indie`) is only wired into `tk-desktop2`. Desktop's
  `tk-desktop.project` uses `use_software_entity: true`, and tk-nuke v0.16.0's
  auto-discovery has no Indie product, so the Nuke (Indie) icon on Desktop
  is driven by the **ShotGrid Software entity** — that record is the real
  switch for 17.1v3 (Windows Path / Args `--indie`), and is a manual SG step.
- No hook changes needed for 17: Nuke 17.1 ships Python 3.11 (same as 16);
  `config/hooks/tk-nuke_actions.py` (copy of tk-multi-loader2 v1.25.3's hook +
  `import_camera`) only uses Read/Camera2/nodePaste/hiero APIs that still
  exist (`Camera2.dll` present in the 17.1v3 install); the comp-only
  workfiles hook has no version-specific code. tk-multi-loader2 not upgraded.
  `tk-nuke.log` already shows Nuke 17.0v4 running through tk-nuke v0.16.0
  since 2026-10-03 — only the "not fully tested" warning, no errors.

### "Not fully tested" popup disabled

- `config/env/includes/settings/tk-nuke.yml` — `compatibility_dialog_min_version: 18`
  on all 8 active tk-nuke instances (asset, asset_step, project, sequence,
  shot, shot_step, nukestudio.asset_step, nukestudio.shot_step — i.e. the
  Indie/comp setup included). Setting verified in tk-nuke v0.16.0's
  `info.yml` (default 16; `VERSION_NEWEST_SUPPORTED = 16.0.99`). Popup only
  shows when major version >= the setting, so 17.x never prompts; the
  warning still goes to `tk-nuke.log`. **Reason:** Adam accepts the risk of
  running an officially-untested Nuke major; the popup on every launch was
  noise for artists. Nuke 18 will prompt again, on purpose. All six
  environments load through Toolkit core with the setting resolved.

### Mac storage root

- `config/core/roots.yml` — `mac_path: Volumes/SameBrain` (no leading `/`,
  relative, so unusable; set in `de6ac3d`) → `/Volumes/SameBrain/Projects`.
  **Assumption:** `S:` is `\\Mastadon\SameBrain` and Windows is
  `S:\Projects`, so the share mounted at macOS's default `/Volumes/SameBrain`
  mirrors it with `/Projects`. Not verified on a Mac. Note the file header
  says it's auto-generated — the matching **ShotGrid LocalStorage record
  (id 4, "primary") Mac Path** must be set to the same value or a future
  core regen will overwrite this. `lpg_merchandizing` has the same bad
  value — not touched (out of scope).

### Mac — DEFERRED (no Mac available to test)

1. Storage root above + SG LocalStorage id 4 Mac Path = `/Volumes/SameBrain/Projects`.
2. `config/core/install_location.yml` has `Darwin: ''`, and Desktop's
   PipelineConfiguration descriptor is a Windows `dev?path=S:\...` — a Mac
   can't load this config at all until the PipelineConfiguration entity
   gets a Mac path/descriptor. Not set; unverifiable without a Mac.
3. Harmony Mac launcher (tk-harmony `6dfa91b` darwin templates): confirm on
   the Mac the `.app` bundle name and whether the **double space** in
   `Harmony  25.2 Premium.app` is real, plus the real `Contents/MacOS/`
   executable name; adjust `startup.py`, re-pin, then live-retest Desktop.
4. **Software entity rule:** any Mac Path on a Software entity (Harmony,
   Nuke, anything) must have the Windows Path set alongside it, or the
   app vanishes from Windows Desktop (2026-10-19 outage).
5. `config/core/interpreter_Darwin.cfg` →
   `/Applications/Shotgun.app/Contents/Resources/Python3/bin/python3`;
   recorded as confirmed in `0d8373f`, but never exercised by a Mac
   launch of this config.
6. Mac Nuke path in `software_paths.yml` is stale (Nuke 16 / Hiero bundle).

---

## 2026-07-29 → 2026-10-19 — Harmony sessions affecting this config (backfill)

Back-filled 2026-11-05 from `S:\Pipeline\tk_TOOLS\tk_Harmony\DEVELOPMENT_NOTES.txt`;
only the LPG-config-relevant parts. Engine-side detail stays in that file.

- **Session 10 (2026-07-29) — server move, `a524298`.** Pipeline moved to
  the new server: `roots.yml` primary → `S:\Projects`, Dropbox root and
  orphaned `schema/dropbox/` removed, `install_location.yml` →
  `S:\Pipeline\learntopaintgood`. Desktop's PC descriptor fixed to point at
  `...\learntopaintgood\config` (not the repo root). Same session: Harmony
  snapshot settings added, `engines.tk-harmony.location` fixed
  (`branch: master` + required SHA pin), Harmony work/publish templates
  corrected to the real folder-per-scene layout
  (`{Context}_{Step}_v{version}/...xstage`), Render publisher wired in, and
  tk-harmony's `normpath()` stopped resolving `S:` to UNC.
- **Session 19 (2026-09-06) — feature branch merged to main.**
  `feature/publish-schema-restructure` fast-forwarded into `main` (16 ahead,
  0 behind, no conflicts), pushed as `0983a3d..a382077`. The live checkout
  has been on `main` since. Also: tk-harmony pin → `ada0714` (Render Nodes
  Color + Alpha PNG).
- **Session 20 (2026-09-15) — Harmony camera data publish + Nuke loader.**
  Camera export reworked around Harmony's real `scene.getCameraMatrix()`
  API (default scene camera only). Config side: `harmony_{asset,shot}_camera_data_{json,chan}`
  templates, "Harmony Camera Data" publish plugin (asset_step/shot_step),
  loader2 Nuke `import_camera` action via `config/hooks/tk-nuke_actions.py`.
  Ran on a temporary `dev` descriptor until committed in **`0d8373f`**
  (2026-10-19, pin `6dfa91b`). Known gap: the JSON's extra camera data
  isn't fully consumed by the Nuke import yet.

---

## 2026-10-19 — Harmony disappeared from Windows Desktop

**Reported by:** Adam — Harmony suddenly missing from Flow Production
Tracking Desktop on Windows, shortly after the Session 21 Mac support pass
(see `S:\Pipeline\tk_TOOLS\tk_Harmony\DEVELOPMENT_NOTES.txt`).

**Root cause:** During the Mac work, the Mac install path had been
temporarily parked in the Harmony Software entity's **Linux Path** field
as a place to store it. Once a Software entity has an explicit path set,
`tk-multi-launchapp` launches from those explicit paths instead of
auto-discovering through `startup.py`'s `scan_software()`. With no Windows
Path set, there was no Windows launcher to register, so Harmony vanished
from the Windows software list.

**Ruled out first:** the uncommitted Session 21 `startup.py` change only
touches the `darwin` `EXECUTABLE_TEMPLATES` entries and parses cleanly; the
Windows install (`HarmonyPremium.exe` under `Toon Boom Harmony 25.2
Premium\win64\bin`) still matches the `win32` template; and nothing in
`tk-desktop.log` since 2026-10-11 points at Harmony.

**Fix:** Adam cleared the parked path out of the Linux Path field.
**Status: Resolved (2026-10-19)** (found and fixed by Adam).

- **Policy (Vikki):** don't use Software entity path fields as scratch
  storage, since any value there changes launch behavior for every
  platform. Park notes in `DEVELOPMENT_NOTES.txt` instead. This also ties into
  Session 21's next step #3: if a Mac Path is ever set on that entity, a
  Windows Path must be set alongside it, or Windows will lose Harmony again.
- ~~**Open (Tom):** tk-harmony is still on the Session 20 temporary `dev`
  descriptor with uncommitted changes in both repos. Commit/push and
  switch back to a pinned `git_branch` SHA once the Mac work is validated.~~
  **Closed (2026-11-05):** resolved the same day by `0d8373f` - tk-harmony
  was committed/pushed as `6dfa91b` and `engines.tk-harmony.location` went
  back to a pinned `git_branch` descriptor (Adam called Windows stable, so
  the pin did not wait for Mac validation). Mac work is tracked separately
  as deferred - see the 2026-11-05 entry above.

---

## 2026-09-13 — Scripts (CustomEntity09) Desktop Publisher integration

**Requested by:** Vikki — a new "Scripts" section on the SG site for Final
Draft (`.fdx`) and PDF screenplay documents, publisher-only integration.
Target path: `PreProduction/Scripts/{CustomEntity09.code}/{code}_{Step}_
v{version}.{ext}`.

**Design decision — no `tk-finaldraft` engine.** Final Draft has no
scripting/plugin API, so there's nothing for a custom engine to hook into
while it's running (no in-app menus, no scene save/open callbacks the way
Nuke/Maya get). A full DCC-integrated solution isn't just premature here, it
isn't applicable — publisher-only is the right scope, not a stepping stone
to something bigger.

**Confirmed via read-only ShotGrid query (project 91 only) before building:**
CustomEntity09's display name is "Scripts", with 4 real Steps already in
active use — **Draft (DFT) → Polish (PLSH) → FinalDraft (FDFT) → ShootDraft
(SDFT)** — matching production reality, so `{Step}` in the template had a
real source to resolve from. `.docx`/`.gdoc` deliberately deferred (Vikki's
call) — `.gdoc` is a Google Drive shortcut stub, not real document content;
`.docx` can be added later with no structural change.

**Implementation — pure config, no custom hook.** Initially scoped as
needing a small custom `tk-multi-publish2` collector hook (comparable to the
Nuke Indie/"Unknown"-user fixes below). Turned out unnecessary: the *stock*
collector already ships a `Publish Templates` setting (publish-type label →
template name) that it stamps onto every collected file item, and the stock
`publish_file.py` hook's no-work-template code path already resolves
`{Script}`/`{Step}` via `Context.as_template_fields()` and auto-fills
`version`/`extension` when missing. Everything below is YAML config only:

- `config/core/templates.yml` — new `Script` key (linked to
  `CustomEntity09.code`), `script_extension` key (`fdx`/`pdf`),
  `script_entity_root`, `script_publish` path.
- `config/core/hooks/pick_environment.py` — routes `CustomEntity09` (+step)
  to new `script`/`script_step` environments, same pattern as Song/SoundFX.
- `config/core/schema/project/PreProduction/Scripts/script.yml` (+ empty
  `script/` dir) — new entity-linked schema folder, so Create Folders
  builds `PreProduction/Scripts/{code}/` per record. Distinct from the
  *static* `PreProduction/Scripts` placeholder that went into the
  `_templates/episodic` template repo on 2026-09-09 — this project didn't
  have that folder yet, and this is real dynamic schema, not a placeholder.
- `config/env/script.yml`, `config/env/script_step.yml` — new environments
  modeled on `song.yml`/`song_step.yml`, but unlike Song this wires up
  `tk-multi-publish2`.
- `config/env/includes/settings/tk-multi-publish2.yml` and
  `tk-shotgun.yml` — new `settings.tk-multi-publish2.script` /
  `settings.tk-shotgun.script` / `.script_step` blocks.

**Status: Resolved (2026-09-14).** Confirmed working live by Adam. Prior to
that, validated without touching live folders: all YAML parses;
`tk.templates['script_publish']` loads through the real Toolkit core and
resolves to exactly the target path; both environments load cleanly via
`sgtk.platform.environment.Environment` with the expected settings; field
resolution correctly requires folders to exist first via the path cache
(normal Toolkit behavior, identical to every existing Asset/Shot template,
not a defect). Full reasoning trail in `DEVELOPMENT_NOTES.md` (2026-09-13
entry).

- **Technical (Tom):** No Software-entity launcher was wired up for Scripts
  (unlike Song/Pro Tools) — wasn't asked for. Trivial to add later
  (`tk-multi-launchapp` + a Final Draft Software entity in SG) if double-
  click-to-launch from Desktop becomes useful.
- **Policy (Vikki):** `.docx`/`.gdoc` support is a config-only addition
  whenever it's wanted — no re-architecture needed, just extend the
  `script_extension` choices and the two `File Types`/`Publish Templates`
  lists.

---

## 2026-09-09 — File Open showing "Unknown" for work file saves (all DCCs)

**Reported by:** Adam Benson, screenshot of File Open for `LPG101_003_220_CMP`
v001 — the "modified by" field showed "Unknown" instead of his name.

**Symptom:** Work files (unregistered, not yet published) listed in File
Open's "All"/"Working" tabs showed "Unknown" for who last touched them,
across DCCs. Publishes were unaffected — those pull `published_by` straight
from ShotGrid.

**Root cause — two problems stacked, found in that order:**

1. **Naive OS-name-to-login matching.** The stock `tk-multi-workfiles2`
   `user_login` hook resolves the OS/filesystem owner of a work file (Windows:
   NTFS owner via a Win32 API call; Mac/Linux: the file's Unix uid via `pwd`)
   and matches that name **directly** against ShotGrid's `HumanUser.login` —
   assumes computer usernames and ShotGrid logins are identical strings, which
   they aren't on this project.
2. **The dominant cause, found testing against the actual file from the
   screenshot:** the OS-owner lookup often returns nothing at all, before any
   name-matching even happens. This project has no Active Directory, so every
   machine keeps its own private local Windows account database — a file's
   NTFS owner isn't a name, it's a machine-specific SID, only resolvable back
   to a name on the exact machine that issued it. A file saved on one machine
   and later browsed from a different machine fails to resolve **even if both
   machines happen to have a same-named local account** ("sleep" on one box
   and "sleep" on another are different SIDs). Confirmed independent of this
   hook's own code — Windows' own `icacls` also failed to resolve the same
   file's owner, raw numeric SID only. Windows error `1332`
   (`ERROR_NONE_MAPPED`). Given this pipeline is routinely used from more than
   one physical machine, this is the dominant cause, not just a naming
   mismatch.

**Fix applied:** Config-local override,
`config/hooks/tk-multi-workfiles2/user_login.py`:
- `save_user()` now stamps the real ShotGrid login — via
  `sgtk.util.get_current_user()`, resolved from the authenticated ShotGrid
  session, not any OS identity — into a hidden sidecar file
  (`.<filename>.sg_saved_by`, dot-prefixed for Mac/Linux convention *and*
  given the Windows hidden attribute) next to the work file at save time.
  Correct regardless of which machine/OS account did the saving. Primary
  path going forward.
- `get_login()` reads that stamp back first; falls back to the legacy
  OS-owner-lookup + a new site-wide `HumanUser.sg_sg_os_logins` field
  translation for files saved before this hook existed (degrades to the old
  `"<name> (System)"` label if neither resolves — never breaks a save).
  `sg_sg_os_logins` is a ShotGrid `list` field (single-select; the doubled
  `sg_` in the field code is ShotGrid auto-prefixing what was typed as
  `sg_os_logins`) — fine for now since both current people (Adam, Laura) use
  one OS account consistently across their own machines via cloud-synced
  logins (Microsoft account / Apple ID), not per-machine local ones.
- Wired via `user_login_hook` in every DCC/step block of the shared
  `config/env/includes/settings/tk-multi-workfiles2.yml` — one file, all
  DCCs. **Real mistake made and caught in the same session:** first attempt
  used the setting name `hook_user_login` (copied the `hook_scene_operation`
  naming pattern without checking) — silently ignored by Toolkit since it
  doesn't match the app's actual manifest key, `user_login_hook`. All 32
  blocks were quiet no-ops until this was found via `grep`ping the app's
  `info.yml` directly. Worth remembering: verify a hook's actual settings key
  against its manifest rather than assuming a naming convention holds.

**Status: Resolved (2026-09-09).** Live-tested against a real Nuke Save As —
confirmed working. Also rolled out (same hook file + wiring) to
`lpg_merchandizing`, `samebrainproductions`, and `the_woodlands` — structurally
verified (correct manifest version, YAML valid, no existing overrides
disturbed) but not live-tested in a DCC on those three specifically.

- **Technical (Tom):** `sg_sg_os_logins` being single-select is a real
  constraint if someone ever needs multiple *different* OS account names
  mapped to one ShotGrid login (e.g. a genuinely different local login per
  machine, no cloud sync) — not needed today, but if it comes up, ShotGrid's
  `Tag List` field type is the fix (a real multi-value type list doesn't
  have), not a workaround in the hook.
- **Policy (Vikki):** onboarding a new artist now needs one extra step
  beyond the normal ShotGrid HumanUser setup: register their OS account
  name(s) as valid value(s) on `sg_sg_os_logins` and select it on their
  record — only matters for attributing *pre-existing* files correctly,
  since every new save is stamped automatically regardless.

---

## 2026-09-06 — Nuke Indie integration: File Save/Open failure + Nuke Studio scaffolding

**Reported by:** Adam Benson, comping in Nuke Indie against `LPG101_003_210`, CMP step.

### Issue 1 — File Save fails with "Please select a single Project!"

**Symptom:** Every "File Save" from the Flow Production Tracking panel while
comping in Nuke Indie failed with a `TankError` popup reading "Failed to save
file: Please select a single Project!" File Open had the same class of
problem. No plain-NukeX-only mode exists to fall back to — Nuke Indie always
opens a Nuke Studio Timeline alongside the NukeX comp session.

**Root cause:** Nuke Indie always runs Foundry's "Studio" application shell —
`nuke.env['studio']` is `True` for this license tier regardless of whether the
artist is doing comp-only work. The stock `tk-multi-workfiles2` hook for
`tk-nuke` (`scene_operation_tk-nuke.py`) branches on the engine's
`studio_enabled` flag: if true, it treats File Save/Open as a **Hiero Project**
operation (`project.saveAs()`), not a plain Nuke script save. That path calls
`_get_current_hiero_project()`, which requires exactly one Project Bin
selected in the Timeline UI to know *which* project to act on. Comp-only work
never has a meaningfully "selected" project — only Indie's always-present
default blank Studio project — so the selection count check
(`len(selection) != 1`) always failed. This is a structural mismatch between
the stock hook (built for real Nuke-Studio-driven editorial) and a comp-only
Indie workflow, not a template/schema bug — confirmed by reading the vendored
hook source directly (`install/app_store/tk-multi-workfiles2/v0.16.0/hooks/
scene_operation_tk-nuke.py`).

**Fix applied:** Added `hooks/tk-multi-workfiles2/
scene_operation_tk-nuke_comp_only.py` — the stock hook's classic-Nuke branch
(`nuke.scriptSave()` / `scriptOpen()` / `scriptSaveAs()`) with the
`studio_enabled` → Hiero-project routing removed entirely. Wired in via
`hook_scene_operation` on the two comp contexts that do real File Save/Open
(`settings.tk-multi-workfiles2.nuke.asset_step` and `.shot_step`). Save/Open
now always act on the actual `.nkind` comp script and ignore Indie's default
Studio project completely.

Also done in the same session, as prerequisite/adjacent work:
- Added `--indie` to the Nuke launcher's args (single icon — no plain-Nuke
  mode exists on this license tier to justify a second one).
- Activated the `tk-nukestudio` engine instance at the `asset_step`/
  `shot_step` level (it existed fully written but commented out in
  `tk-nuke.yml`/`env/*.yml` — stock scaffolding nobody had finished), plus the
  templates it depends on (`hiero_project_work`/`publish`/`_area`/`snapshot`,
  new `editorial_root: Editorial/NukeStudio`) and `tk-multi-snapshot.hiero`.

**Status: Resolved (2026-09-06).** File Save and File Open both confirmed
working by Adam against a real shot comp. Committed on
`feature/publish-schema-restructure` (`2a60243`), pushed.

**Update 2026-09-10:** ported to `samebrainproductions`
(`S:\Pipeline\samebrainproductions`, same tools, older single-root schema —
not a template lineage of `learntopaintgood`, a separate standalone
installation, untracked by git same as it was for the "Unknown" user fix). All
five pieces applied: the comp-only `scene_operation_tk-nuke_comp_only.py`
hook (copied verbatim, wired via `hook_scene_operation` on
`tk-multi-workfiles2.nuke.asset_step`/`.shot_step`, alongside the existing
`user_login_hook` from the previous fix), `--indie` launcher args, the
`tk-nukestudio.asset_step`/`.shot_step` blocks uncommented in `tk-nuke.yml`
(Project-level block left deferred, same as the source), `tk-multi-snapshot.hiero`
uncommented, and `editorial_root`/`hiero_project_*` templates added to
`templates.yml` (adapted to this config's flat `Seq/Shot` root naming — no
`root_name` overrides needed, same as the source since Editorial is a
project-level root not tied to Asset/Shot). YAML validated and the hook
byte-compiled at port time; **confirmed working live by Adam (2026-09-10)** —
File Save/Open tested in a real Nuke Indie session on `samebrainproductions`,
no issues. Committed on `main` (`c9e4e0d`), pushed.

- **Technical (Tom):** the `tk-nukestudio` engine instance is scaffolded but
  currently **unreachable** — the single "Nuke" launcher hardcodes
  `engine: tk-nuke`, so Toolkit never bootstraps as `tk-nukestudio` regardless
  of Indie/Studio mode. Reaching it later would need a second launcher entry
  (`engine: tk-nukestudio`), which reopens the single-icon-vs-two-icon
  tradeoff. The deferred Project-level block in `tk-nuke.yml` (full
  EDL-driven editorial) also still needs `tk-hiero-export`'s own templates
  (`hiero_plate_path`, `hiero_render_path`) audited against the current
  schema before it's safe to activate — not done, not attempted.
- **Policy (Vikki):** comp-only Nuke Indie is the sanctioned workflow for now.
  Adam tried real Nuke-Studio-driven editorial (EDL out of DaVinci → shot
  work/comp in the Studio timeline → renders back to DaVinci) previously and
  moved off it — EDL-driven naming/conform drift plus a non-working ShotGrid
  install at the time. Revisit only with a concrete plan for the naming-drift
  problem, not just because the engine scaffolding now exists.

---

## 2026-08-20 — Asset-context Maya session: menu loss, publish failure, cross-version scene corruption

**Reported by:** Adam Benson, working the `FrootLoopEyes` asset (PRP), Rig step,
then `LPG102_002_080` shot, Lighting step.

### Issue 1 — Publish/Loader/Snapshot/File Save menus disappear after File Open

**Symptom:** Launching Maya from a Task (with Step assigned) showed the full
toolkit menu correctly. The instant `File Open` was used to open the asset's
work file, the menu collapsed to just `File Open` — Publish, Loader, Snapshot,
File Save all vanished.

**Root cause:** Case mismatch between the folder-creation schema and the path
templates:
- `config/core/templates.yml` → `asset_root: Assets/{sg_asset_type}/{Asset}/{Step}` (capital **A**)
- `config/core/schema/project/assets` (folder-creation schema, pre-fix) was lowercase **a**ssets

Windows' case-insensitive filesystem let folders/files save and open fine, but
Toolkit's **path cache** (SQLite db mapping disk paths back to ShotGrid
entities) stores paths exactly as the schema created them — lowercase. When
`tk-multi-workfiles2` opens a file, it builds the path via `templates.yml`
(capital `Assets`) and asks `sgtk.context_from_path()` to resolve context from
it. That's a case-sensitive lookup against the path cache, so `Assets` ≠
`assets` → no match → context silently degrades to Project-only → engine
reloads into the bare `project` environment, which only has `File Open`.

Confirmed via `tk-maya.log` with `debug_logging` temporarily enabled: the
engine explicitly logged switching from the full `asset_step` context down to
`Entity: None / Step: None / Task: None` right after the File Open action,
with no error — a silent degrade, not a crash.

**Fix applied:**
- Renamed `config/core/schema/project/assets` → `Assets` (git-tracked, matches
  `templates.yml` capitalization for all future folder creation).
- Patched the local `path_cache.db`
  (`%APPDATA%\Shotgun\<site>\p91c67\path_cache.db`) additively — inserted
  corrected-case (`/Assets/...`) rows alongside the existing stale lowercase
  rows for every Asset-side entry, for `FrootLoopEyes` first, then swept the
  rest (53 lowercase rows found, 30 needed a new corrected row inserted; 23
  already had one from an earlier partial fix). No rows deleted, nothing on
  the Shot side touched (Shots use a different schema branch and were
  unaffected throughout).

**Follow-up:** New assets created from here on are fine automatically. Any
*other* pipeline configuration / artist machine's local path cache that still
only has the lowercase rows for older assets will need the same treatment —
either re-run **Create Folders** in ShotGrid on the affected Task/Asset (the
supported route; also fixes ShotGrid's event log so other machines sync
correctly), or a manual cache patch like the one done here.

### Issue 2 — File Open not auto-launching at Maya startup

**Symptom:** Separate from Issue 1 — File Open used to auto-launch when
entering an asset/shot context in some environments but not others.

**Root cause:** `settings.tk-multi-workfiles2.maya.asset_step` and
`.shot_step` (in `config/env/includes/settings/tk-multi-workfiles2.yml`) were
missing `launch_at_startup: true`, unlike the plain `asset`/`shot`/`project`
environments which reference a dedicated `launch_at_startup` settings block.

**Fix applied:** Added `launch_at_startup: true` directly to both the
`maya.asset_step` and `maya.shot_step` blocks.

### Issue 3 — Publish fails: "missing keys required for the publish template: ['name']"

**Symptom:** Publishing a Maya asset session failed validation on the
"Publish Session Geometry" (Alembic cache) plugin.

**Root cause:** Template field mismatch in `config/core/templates.yml`:
- `maya_asset_work` → `{code}_{Asset}_{sg_asset_type}_{Step}_v{version}.{maya_extension}` (no `{name}` field)
- `asset_alembic_cache` (old) → `{name}.v{version}.abc` (**requires** `{name}`)

The stock `publish_session_geometry.py` hook extracts fields from the current
scene path via the *work* template, then applies those same fields to the
*publish* template — it never supplies a `name` itself (unlike Nuke/Houdini/AE
templates elsewhere in this config, which get `{name}` from a node/comp name
via their own collectors). Since `maya_asset_work` never produces `name`,
`asset_alembic_cache` could never resolve — every asset geometry publish hit
this error. Confirmed the same broken reference exists in
`settings.tk-multi-publish2.3dsmax.asset_step`.

**Fix applied:** Redefined `asset_alembic_cache` to
`{code}_{Asset}_{sg_asset_type}_{Step}_v{version}.abc`, matching every other
asset-side publish template's naming convention (e.g. `maya_asset_publish`)
and using only fields `maya_asset_work` actually produces.

**Noted, not fixed (out of scope):** `settings.tk-multi-publish2.3dsmax.asset_step`
references a `Work Template: max_asset_work` that **does not exist anywhere**
in `templates.yml` — 3ds Max asset publishing is broken independently of the
above and was not touched this session.

### Issue 4 — Maya cross-version scene corruption (2025.1 ↔ 2025.3)

**Symptom:** Opening a scene last saved on a 2025.3 install into a 2025.1
install (and then reopening that same file back on 2025.1 later) produced:
a Maya "file could not be verified as safe" PySide/Qt security popup (never
seen before on that machine), `Invalid flag '-tangentScale'` errors, dependency
graph `Cycle` warnings, and an explicit `Errors have occurred while reading
this scene that may result in data loss` warning. The Maya log's key line:

```
# Error: file: .../LPG102_002_080_LGT_v001.ma line 13: Unknown Maya file version: 2025ff03.
```

**Root cause:** Maya forward/backward file-format compatibility limitation
between point releases — `2025ff03` is a file-format version stamp written by
2025.3 that 2025.1 doesn't recognize. Maya force-parses the file best-effort
anyway, producing the cascading flag/cycle/data-loss errors. **Not a tk-config
issue** — nothing in this repo touches Maya's own file format or its scene
security scanning. Separately reported render failures (EXR/PNG both failing
immediately with "Permission Denied," on a newly-migrated render server) are
still unconfirmed/pending a clean re-test — not yet tied to this or any other
root cause.

**Status: Resolved (2026-08-21).** No config changes made or needed — this
was never a tk-config issue. Adam upgraded both machines so all Maya
installs on this project are now on a consistent version, closing the
version-pinning gap that caused the cross-version corruption. Recommendations
for the record:
- **Technical (Tom):** the specific file that got touched by the version
  mismatch (`LPG102_002_080_LGT_v001.ma`) may still carry the flag/cycle
  data-loss damage logged above from the 2025.1 force-parse — worth a scene
  health check (re-open, check Script Editor for residual errors, verify the
  rig connections that threw the Cycle warnings) next time it's opened, rather
  than assuming the version fix alone repaired already-written data.
- **Policy (Vikki):** worth keeping as a standing rule going forward — as new
  machines/artists join, confirm Maya point-release matches the rest of the
  team before they start opening scenes, rather than discovering a mismatch
  after the fact.
