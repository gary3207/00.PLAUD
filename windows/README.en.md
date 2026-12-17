# Hermes PLAUD → Obsidian (Windows)

> 🇰🇷 한국어: [README.md](README.md)

> This folder is for **Windows** only. For macOS, use [`../mac`](../mac/README.en.md). The `source/...` relative paths and commands below are relative to this `windows/` folder. The repository restructuring (former `source/` → `windows/source/`) changed the GitHub installation path.

A Hermes standalone plugin that manually imports PLAUD Transcript, all Summaries and Highlights as source-preserving Markdown. There is no automatic scheduling, scheduler or modification to Hermes Core. The optional Kanban companion plugin runs only cards the user moves to Ready.

## Current structure: Import engine + optional Kanban companion

- `source/`: Source based on the `hermes-plaud` Import engine v1.0.1. Includes authentication diagnostics, `f_` ID compatibility, translation connection recovery and preservation of incomplete source text while retaining successful translation caches and filename policy.
- `source/kanban/`: Separate `hermes-plaud-kanban` companion plugin v1.0.0. Reuses the engine in the same Profile and manages the Scheduled manual wait → Ready start → Running → Done/Blocked flow.
- Install the two plugins separately. The existing engine-only installation command is unchanged.
- See the [PLAUD Kanban guide](PLAUD_Kanban_사용안내.en.md) for Kanban installation, reconstruction, cancellation and verification. Personal cards, run history and authentication are not restored from the repository.
- The existing v1.0.1 Release ZIP distributes only the engine. To reconstruct the Kanban companion as well, use a current repository commit containing both installation paths. Previous Releases/tags are unchanged.
- The companion plugin also includes the current operational skill `plaud-kanban-manual-jobs`. Access it as `hermes-plaud-kanban:plaud-kanban-manual-jobs` in a new enabled Hermes session; no separate local skill copy or personal project path is required.

## Behavior

- Initially imports all available material. On later runs, it queries the full inventory but processes only new, changed or missing files.
- Transcript: Preserves original speakers, timestamps, speech paragraphs and line breaks, adding Korean translations after non-Korean speech.
- Summary/Highlights: Adds a complete Korean translation after the original. It does not resummarize.
- If a translation fails validation, `[원문참조]` ("see original") is shown for that translation unit and the original is preserved unchanged. If no translation is available, only the marker is provided. No automatic corrective retranslation is performed.
- Korean source text is not translated. Mixed sentences containing English product names, for example, may be translated conservatively.
- Only outputs with confirmed plugin ownership are overwritten atomically. Unrelated notes are protected, and notes for material deleted from PLAUD are not automatically deleted.
- Successful translation and render caches are reused when the source is unchanged. A model change alone does not trigger retranslation.
- Filenames are `YYYY-MM-DD HH-MM-SS - <meeting title> - Transcript/Summary/Highlights.md`. Internal IDs are retained in frontmatter, not filenames. A short 8-character discriminator is appended only on filename collision.
- New notes are saved under the output folder in `YYYY/MM/` by recording date. Example: `Meeting Minutes/2026/10/`. Unknown dates are saved under `날짜 미상/` ("date unknown"). Existing notes are updated where found, without automatic relocation.
- Dates and times stored in the source are retained without guessing and converting timezones. Numeric epochs are interpreted as UTC. Long titles are shortened to fit filename limits, while the body and original title remain unchanged.

## Select folders to import (My files)

You can select **only the folders to import from PLAUD My files**. Multiple folders can be selected, including their subfolders. If not configured, everything is imported as before.

```text
hermes plaud folders                            # list folders and the current selection
hermes plaud folders --set Personal             # only the Personal folder (with subfolders)
hermes plaud folders --set Personal Oracle      # several folders
hermes plaud folders --set "Personal/Subfolder"   # a subfolder as parent/child path
hermes plaud folders --clear                    # import everything again
```

- Selection is stored **per Hermes Profile (computer)**. For example, Mac uses `Personal`, and the office PC uses `Oracle`. The settings key is `plugins.entries.hermes-plaud.settings.folders`; the `/plaud folders …` chat command is equivalent.
- Folder names are case-insensitive; quote names containing spaces. An unknown name is not saved, and available folders are listed.
- The official MCP inventory has no folder information, so folders are read through the PLAUD web API. This requires `hermes plaud image-login` first. Recordings are selected by matching MCP recording IDs.
- With folders selected, expired authentication, missing folders or abnormal web API responses **stop the run rather than importing everything**. Error codes: `IMAGE_WEB_LOGIN_REQUIRED` (rerun image-login), `FOLDER_NOT_FOUND` (check the name), `FOLDER_PAGINATION`, `FOLDER_SCHEMA`, `FOLDER_TREE_TOO_LARGE` (possible web API structure change).
- Changing the selection does not delete or move existing notes. Subsequent runs simply do not process recordings outside the selection. Manual Kanban runs follow the same selection.
- The `folder_filter` in the `sync` result JSON contains selected folders, the number of items in folders (`recordings_in_folders`), the actual target count (`selected`), and the count of items in folders but absent from the MCP inventory (`not_in_mcp_inventory`). Additional files from recordings containing two or more files may appear in this count.
- This depends on the internal PLAUD web API (`/file-app/v4/folders/content`), so service structure changes may require maintenance.

## Summary cover images and Vault attachment folder

Summary `plaud://image?type=summaryCard` references are preserved in the source, and the original cover file is saved under `_attachments/YYYY/MM/<recording-ID>/<card-ID>.<ext>` in the output folder and embedded locally. Even if the source and Korean translation have the same reference, only one image file and display block are used. Original PNG/JPEG/WebP bytes are preserved, with a maximum of 20 MiB and MIME, file signature, path and ownership checks. Unknown dates use `날짜 미상/`.

Text uses the existing official MCP; covers use separate **Web workspace API authentication**. Only at initial authentication or reauthentication, newly issued workspace access/refresh tokens are obtained through normal Web authentication in the user's external Aside. Existing cookies, localStorage and saved tokens are not extracted. The new authentication response is sealed in the browser page with a one-time key before transfer, encrypted with current-user Windows DPAPI, and stored outside the Vault in `plugin-data/hermes-plaud/web-auth/credentials.bin`. Tokens and signed URLs are not recorded in notes, logs or Git.

Normal collection and token refresh use the Python HTTPS API and do not invoke Aside, DOM, screenshots or browser processes. The API Bearer is sent only to the validated workspace API origin, not to image storage requests. Initial authentication requires the existing external Aside/CLI and cryptography bundled with Hermes, but does not install a browser package or new Python dependencies. Encrypted storage is bound to the current Windows user; moving to another device or user requires image-login again.

The existing single-cover Import scope is retained, mapping originals by the exact `meta.file_id` and `relation_content_mapping[<cover ID>]` in file details. Legacy `oc_su_..._iN` also uses the same API; filenames, order and prefix conversion are not guessed. Multiple covers or an incomplete reference list are reported as image failures while valid text is preserved.

```text
hermes plaud image-login
hermes plaud images
```

The first command verifies the account/workspace matches the official MCP current-user and obtains and encrypts API tokens through normal Web authentication in external Aside. If not logged in, it opens Aside and returns authenticated:false; log in and rerun image-login. Opening a window alone is not reported as success. The second command backfills only images for existing owned Summaries without browser, MCP source retrieval or model translation. Changed notes are kept in private `backups/media-*`, and results in `last-media-report.json`; the existing business Import's `last-report.json` and run History are not changed.

To specify an Aside profile, save the ID found with `aside host profiles --host local` using `hermes config set plugins.entries.hermes-plaud.settings.aside_profile "<Aside profile ID>"`. It does not change Aside's global default profile or other account settings.

Normal `sync` and Kanban Import also process Summary covers. Image status is checked even if text has not changed; images and notes with identical bytes are not rewritten. Currently, the image original is fetched on every manual run to avoid missing cover changes, so network downloads are not guaranteed to be skipped. Missing local images are recovered without retranslation. On image failure, already saved source text, translations and valid notes are preserved and the failure is reported; `IMAGE_WEB_LOGIN_REQUIRED` is reported when image login is needed.

This feature targets Summary covers. Photo attachments during recording, separate Ask Plaud Infographics and SVG/GIF are outside the current scope. Because this is an internal Web API, not a public MCP image API, server contract changes may require maintenance. Refresh expiry, revocation or SSO requirements require image-login reauthentication; a single initial login does not guarantee permanent unattended operation. Business runs do not automatically open a browser as a fallback when authentication is absent. Offline tests and actual account, installation and image verification are distinguished separately.

## Rename legacy cryptic filenames (v1.0.1)

Normal Import also automatically updates existing filenames after confirming ownership. If the source is unchanged, only the filename is changed and no retranslation occurs. To rename existing notes without account or model calls, run `rename_notes.py` from the installation or project.

```text
<Hermes-Python> -B source/rename_notes.py --home "<HERMES_HOME>" --vault "<absolute vault path>" --output "<output folder>"
<Hermes-Python> -B source/rename_notes.py --home "<HERMES_HOME>" --vault "<absolute vault path>" --output "<output folder>" --apply
```

By default, only the change plan is shown. `--apply` validates ownership, body hash, duplicates and paths, creates a ZIP of original names and contents in private `plugin-data/hermes-plaud/backups`, and then renames only. Source, translation and mtime are preserved; unrelated notes are unchanged. It stops on duplicate ownership or body modifications. Do not upload private backups or `rename-report.json` to GitHub.

## Organize existing notes into year/month folders once

Run from the repository root when no PLAUD Job/Import is running. `--folders` moves notes into `YYYY/MM/` folders by stored recording date without changing filenames. Unknown dates use `날짜 미상/`.

```text
<Hermes-Python> -B source/rename_notes.py --home "<HERMES_HOME>" --vault "<absolute vault path>" --output "<output folder>" --folders
<Hermes-Python> -B source/rename_notes.py --home "<HERMES_HOME>" --vault "<absolute vault path>" --output "<output folder>" --folders --apply
```

The first command only shows the move plan. `--apply` uses the existing private ZIP backup, ownership, path and collision checks, preserving filenames, contents and modification times. On repeat runs, already organized notes are not moved. It does not run Import, retranslation or automatic scheduling, and does not change unrelated notes.

## Prerequisites

- Hermes Agent, the Python environment used by Hermes, Node.js and npm are required.
- Verified in the current Windows environment. Installation paths and CLI reconstruction on Linux/macOS are unverified.
- Prepare an existing Obsidian vault and the name of an output folder under the vault.
- PLAUD login and Hermes model authentication are separate. Do not provide passwords, authentication codes or tokens in chat.
- Translation may make actual model requests. The initial full translation of long records may take a long time.
- Text collection uses the official npm package `@plaud-ai/mcp@0.3.14`. Summary covers use external Aside only for initial authentication and reauthentication; normal original URL retrieval, download and token refresh use the direct HTTPS API.

## Install from GitHub

The current repository is public and source access does not require account authentication. In environments requiring authentication under GitHub access policy, use the account's credential helper. PLAUD and model authentication are separate from source download.

```text
hermes plugins install gary3207/00.PLAUD/windows/source --no-enable --yes-deps
```

To reconstruct an exact version, specify a verified 40-character commit SHA with `--ref`.

After installing the plugin, run the following with **Hermes-managed Python that can import the Hermes module**. Do not confuse it with ordinary system Python. `HERMES_HOME` must be the actual home of the Profile to use.

```text
<Hermes-Python> -B <HERMES_HOME>/plugins/hermes-plaud/install_local.py --runtime-only --vault "<absolute vault path>" --output "<output folder under the vault>"
hermes plugins enable hermes-plaud --no-allow-tool-override
hermes plaud status
hermes plaud login
hermes plaud sync
```

`--runtime-only` prepares only the runtime and settings for the same already-installed code. It does not overwrite plugin code. Hermes model settings are used, so no separate model API key is entered in this plugin.

If npm reports `UNABLE_TO_VERIFY_LEAF_SIGNATURE`, first resolve certificate trust in that environment. Do not disable TLS verification. Only when required packages and dependencies are already cached, the same pinned version can be prepared with command-scoped `npm_config_offline=true`. This does not replace online download verification on a new PC.

## Install from ZIP or clone

Run from the extracted distribution ZIP or cloned repository folder.

```text
<Hermes-Python> -B source/install_local.py --vault "<absolute vault path>" --output "<output folder under the vault>"
hermes plugins enable hermes-plaud --no-allow-tool-override
hermes plaud status
hermes plaud login
hermes plaud sync
```

If an existing plugin folder is present, normal installation stops. Do not delete it arbitrarily. Identical code can be configured with `--runtime-only`, but version replacement requires checking the diff, state and installation source first.

## Manual use and reports

```text
hermes plaud status
hermes plaud sync
```

In a new Hermes session, `/plaud status` and `/plaud sync` are also available. CLI execution is recommended for a long initial Import.

- Check `failed` and `pending` in the final CLI JSON. **Do not judge complete success from the exit code alone.**
- `Highlights: unavailable` in `pending` means that material was unavailable; Highlights are not invented.
- `${HERMES_HOME}/plugin-data/hermes-plaud/last-report.json` reports the scope of the last run. Do not mistake partial reprocessing totals for full account totals.
- Source, translation cache, authentication and runtime are stored in `${HERMES_HOME}/plugin-data/hermes-plaud`. Do not include them in the Vault, GitHub or distribution ZIP.
- JSON structure, speech IDs, source linkage and file boundaries are validated, but semantic translation accuracy is not guaranteed. Check the original for `[원문참조]` sections.

## Development and verification

Implementation, tests, installation and verification scripts are under `source/`. Both test suites use the Hermes module and dependencies in its managed Python. They use synthetic data and temporary home/board without external account or model calls.

```text
PYTHONPATH=source python -B -m unittest discover -s source/tests -v
PYTHONPATH=source/kanban python -B -m unittest discover -s source/kanban -p "test_*.py" -v
```

`source/verify_install.py` verifies actual installation, enablement, command discovery and runtime handshake in a separate temporary Hermes home/vault without logging in. GitHub installation tests can specify `--repo` and an exact `--revision`.

`source/verify_live.py` is a repeat-run test that reads an authenticated real account while blocking model calls. It intentionally fails if new records appear or retranslation is needed. Missing-output recovery is reproduced in a temporary private vault without deleting real notes.

`source/retry_failed.py` is an operational helper for manually reprocessing only failed records in a specified existing report. Reports and personal data are not included in the repository.

## License

MIT. The official PLAUD npm package, Hermes and their services have their own applicable terms and licenses.
