# Hermes PLAUD → Obsidian

> 🇰🇷 한국어: [README.md](README.md)

A Hermes Agent plugin that brings meeting records from the PLAUD voice recorder into an Obsidian vault as Markdown notes. Everything runs only when you start it; the plugin itself has no automatic time schedule.

- **Source Import (`sync`)**: keeps the Transcripts, Summaries and Highlights that PLAUD produced exactly as they are, and appends a Korean translation to every part that is not in Korean. Windows and macOS.
- **Local processing (`local-sync`)**: downloads the recording audio and transcribes, diarizes and summarizes it with local models on this computer. macOS only.
- **Manual Kanban runs**: move the waiting card to Ready on a Hermes Kanban board to run the Import; progress stages and the result stay on the card.

The platform folders (`windows/`, `mac/`) must each install on their own, so they do not share code and are maintained separately.

## Features

| Feature | What it does | Windows | macOS |
|---|---|:-:|:-:|
| Source Import | Saves the Transcript (speakers, timestamps and paragraphs kept), all Summaries and Highlights as source-preserving Markdown. No re-summarizing | ✅ | ✅ |
| Korean translation | Appends a translation made by the model configured in Hermes after every non-Korean utterance and Summary. Units that fail checks are marked `[원문참조]` ("see original") and the original is kept | ✅ | ✅ |
| Incremental runs | Reads the full list every time but processes only new, changed or missing files. Reuses translation and render caches when the source is unchanged | ✅ | ✅ |
| Folder selection | Import only chosen PLAUD My files folders (several allowed, subfolders included) — `hermes plaud folders` | ✅ | ✅ |
| Summary cover images | Saves the original Summary card image in the vault and embeds it locally — `image-login`, `images` | ✅ | ✅ |
| File names and folders | `YYYY-MM-DD HH-MM-SS - <title> - <kind>.md`, one `YYYY/MM/` folder per recording month. `rename_notes.py` tidies existing notes in one pass | ✅ | ✅ |
| Manual Kanban runs | Separate plugin `hermes-plaud-kanban`. Runs only cards moved to Ready; shows cancel, failure and waiting-for-login states on the card | ✅ | ✅ |
| Local processing | Audio → Cohere Transcribe 2 transcription → Nemotron diarization → local LLM (Qwen4) summary. Rename speakers in one place, Korean lines under English utterances, ▶ play links per utterance | — | ✅ |

## The two processing paths

| | Source Import (`sync`) | Local processing (`local-sync`, macOS) |
|---|---|---|
| Input | Transcript, Summary and Highlights text made by PLAUD (official MCP `@plaud-ai/mcp@0.3.14`) | Recording audio (download URL from the official MCP `get_file`) |
| Transcript and speakers | As PLAUD produced them | Cohere Transcribe 2 + Nemotron-3-Diarization (local) |
| Summary | PLAUD's Summary as is (no re-summarizing) | Written by an OpenAI-compatible local LLM server |
| Translation | Every non-Korean part, model configured in Hermes | English utterances only, local LLM |
| External model calls | Depends on the Hermes configuration | None |
| Notes | `<output folder>/YYYY/MM/… - Transcript/Summary/Highlights.md` | `<vault>/Meeting Minutes/YYYY/MM/… - Transcript/Summary.md` + `_audio/` |
| Target vault | The one configured vault | A vault per top-level PLAUD folder |

Do not mix notes from both paths in the same folder of one vault. `sync` may treat local-processing notes as its own and rewrite them.

## How it works

**Source Import (`sync`)**

1. Prepare: check output paths, take the run lock, index existing notes
2. List: fetch the full PLAUD list and check IDs and duplicates (only recordings in the selected folders, if any)
3. Per record: read the source → compare for changes, unfinished work and integrity → skip if unchanged, otherwise use the cache or translate → render text → fetch and save the Summary cover → safety checks, then atomic save and file-name update
4. Finish: re-index and verify the outputs, write the result JSON and `last-report.json`

**Local processing (`local-sync` → `local-audio`)**

1. Apply speaker names edited in Obsidian to existing notes
2. Download the audio of new recordings → convert to 16 kHz
3. Transcribe and diarize (run through the shared memory guard LMC) → save the Transcript note
4. Summarize with the local LLM → save the Summary note (on failure the Transcript stays and only the summary is retried next run)
5. Add a Korean line under each English utterance
6. `local-audio`: save compressed audio in the vault and add ▶ play links to utterance headings and to the times in the Summary's `## 확인 필요` ("needs checking") section

## Repository layout

```text
README.md / README.en.md        this document
LICENSE                         MIT
windows/                        Windows version
├─ README.md                    install, behavior and operations guide
├─ PLAUD_Kanban_사용안내.md      manual Kanban run guide
├─ VERIFICATION.md              verification record (English original, Korean VERIFICATION.ko.md)
└─ source/                      Import engine plugin hermes-plaud
   ├─ plugin.yaml, __init__.py  plugin definition and the hermes plaud command
   ├─ plaud_obsidian/           engine modules (table below)
   ├─ install_local.py          runtime setup and settings
   ├─ verify_install.py         install and handshake check in a temporary Hermes home
   ├─ verify_live.py            repeat-run test on a real account (model calls blocked)
   ├─ retry_failed.py           reprocess only the failed records of a report
   ├─ rename_notes.py           tidy existing note names and YYYY/MM folders
   ├─ build_package.py          build the release ZIP
   ├─ tests/                    offline tests
   └─ kanban/                   Kanban connector plugin hermes-plaud-kanban (+ operating Skill, tests)
mac/                            macOS version (same layout as windows/)
├─ README.md, PLAUD_Kanban_사용안내.md, VERIFICATION.md (+ .en.md English versions)
├─ source/                      same layout as above + local processing modules
└─ scripts/                     plaud-hourly.sh, plaud-hourly-stages.json (run local processing from Kanban)
```

| Module (`source/plaud_obsidian/`) | Role |
|---|---|
| `provider.py`, `mcp_transport.py` | Official PLAUD MCP connection, list and source reads |
| `engine.py` | Note index, path and file-name decisions, atomic saves, ownership checks |
| `documents.py` | Markdown rendering of Transcript, Summary and Highlights |
| `translation.py` | Korean translation through the Hermes model (split into 12,000-character units, cached) |
| `folders.py` | My files folder tree and selection |
| `media.py`, `web_media.py`, `workspace_api.py`, `workspace_login.py` | Summary cover images and web API authentication |
| `aside_login.py` | PLAUD login through the Aside browser |
| `local_pipeline.py`, `local_stt.py`, `speakers.py` | Local processing pipeline, transcription and diarization runs, speaker names, translations and play links (macOS only) |

## Getting started

The platform READMEs list the exact prerequisites and commands. The overall order is the same.

1. **Prepare**: Hermes Agent (with its bundled Python, Node and npm), an existing Obsidian vault and the name of an output folder inside it. Summary covers and folder selection also need the Aside browser and CLI.
2. **Install**: `hermes plugins install gary3207/00.PLAUD/<windows|mac>/source --no-enable --yes-deps`
3. **Set up the runtime**: with a Python that can import the Hermes dependencies, run `install_local.py --runtime-only --vault "<absolute vault path>" --output "<output folder>"`
4. **Enable and log in**: `hermes plugins enable hermes-plaud --no-allow-tool-override` → `hermes plaud status` → `hermes plaud login`
5. **Run**: `hermes plaud sync`, then check `failed` and `pending` in the result JSON
6. **Optional**: folder selection (`folders`), covers (`image-login` → `images`), the Kanban connector (install `.../source/kanban` separately), macOS local processing (`local-config` → `local-sync` → `local-audio`)

To rebuild an exact version, pass a verified 40-character commit SHA to the install command with `--ref`. Install the engine and the Kanban connector from the same commit.

## Commands

| Command | What it does | Platform |
|---|---|---|
| `hermes plaud configure --vault <path> --output <folder>` | Set the vault and output folder | Both |
| `hermes plaud status` | Show settings and whether the runtime is installed | Both |
| `hermes plaud login [--aside]` | Log in to PLAUD (`--aside`: approve in the Aside browser) | Both |
| `hermes plaud sync` | Run the source Import | Both |
| `hermes plaud folders [--set …] [--clear]` | Show, set or clear the folders to import (needs `image-login` first) | Both |
| `hermes plaud image-login` | Web login for Summary covers and folders (first time and re-auth only) | Both |
| `hermes plaud images` | Backfill covers of existing Summaries only (no retranslation) | Both |
| `hermes plaud local-config [--set folder=vault …]` | Map PLAUD folders to vaults for local processing | macOS |
| `hermes plaud local-sync [--limit N]` | Local transcription, diarization and summary | macOS |
| `hermes plaud local-audio [--record ID …]` | Save audio and add ▶ play links | macOS |
| `hermes plaud speakers [--set note S1=Name …]` | Apply edited speaker names | macOS |
| `hermes plaud-kanban initialize\|status --board <board>` | Create the waiting Kanban card, show its status | Both (connector plugin) |

In a new Hermes session the same commands work as chat commands, e.g. `/plaud status`. `hermes plaud` exits with code 0 even when it fails, so **judge success by `success`, `failed` and `pending` in the result JSON**.

## What ends up in the vault

```text
<vault>/<output folder>/
├─ 2026/10/2026-10-23 09-00-00 - Meeting title - Transcript.md
├─ 2026/10/2026-10-23 09-00-00 - Meeting title - Summary.md
├─ 2026/10/2026-10-23 09-00-00 - Meeting title - Highlights.md
├─ 날짜 미상/                          notes whose recording date is unknown ("date unknown")
└─ _attachments/2026/10/<recording ID>/   original Summary covers
```

- Internal IDs live in the frontmatter, not in file names. An 8-character suffix is added only when names collide.
- On macOS, with a folder selection new notes go to `<output folder>/<selected folder path>/YYYY/MM/`. Windows uses `YYYY/MM/` even with a selection.
- Existing notes are updated where they are found; they are never moved or deleted automatically, including notes of recordings deleted in PLAUD.
- Local-processing notes are saved in `<vault>/Meeting Minutes/YYYY/MM/` and their audio in `<vault>/Meeting Minutes/_audio/YYYY/MM/<recording ID>.mp3`.

## Data and security

- Source and translation caches, the runtime, credentials, run reports (`last-report.json`) and backups live outside the vault in `${HERMES_HOME}/plugin-data/hermes-plaud/`. Kanban run records are in `plugin-data/hermes-plaud-kanban/`.
- Web login tokens for covers and folders are stored encrypted: current-user DPAPI on Windows, AES-256-GCM with a key in the login Keychain on macOS. If the Keychain is locked, nothing is stored in plain text and the command stops.
- PLAUD login and Hermes model authentication are separate. Never send passwords, codes or tokens in chat.
- Personal meeting data, credentials, run records and vault contents are not part of this repository or the release ZIP.
- Covers and folders rely on PLAUD's internal web API, not a public one, so changes on PLAUD's side may require maintenance.

## Platform status

| Platform | Engine / Kanban connector | Status |
|---|---|---|
| Windows | `hermes-plaud` 1.1.0 / `hermes-plaud-kanban` 1.0.0 | Verified in operation up to v1.0.1. The 1.1.0 folder selection has not been run on Windows ([verification record](windows/VERIFICATION.md)) |
| macOS | `hermes-plaud` 1.2.0-macos / `hermes-plaud-kanban` 1.1.0-macos | Offline and isolated-install checks passed. Source Import not yet verified on a live account; local processing runs on a live account ([verification record](mac/VERIFICATION.en.md)) |

## Documentation

| Document | 한국어 | English |
|---|---|---|
| Windows install, behavior, operations | [windows/README.md](windows/README.md) | [windows/README.en.md](windows/README.en.md) |
| Windows manual Kanban runs | [windows/PLAUD_Kanban_사용안내.md](windows/PLAUD_Kanban_사용안내.md) | [windows/PLAUD_Kanban_사용안내.en.md](windows/PLAUD_Kanban_사용안내.en.md) |
| Windows verification record | [windows/VERIFICATION.ko.md](windows/VERIFICATION.ko.md) | [windows/VERIFICATION.md](windows/VERIFICATION.md) |
| macOS install, differences, local processing | [mac/README.md](mac/README.md) | [mac/README.en.md](mac/README.en.md) |
| macOS manual Kanban runs | [mac/PLAUD_Kanban_사용안내.md](mac/PLAUD_Kanban_사용안내.md) | [mac/PLAUD_Kanban_사용안내.en.md](mac/PLAUD_Kanban_사용안내.en.md) |
| macOS verification record | [mac/VERIFICATION.md](mac/VERIFICATION.md) | [mac/VERIFICATION.en.md](mac/VERIFICATION.en.md) |

The macOS README describes only what differs from Windows and points to the Windows README for shared behavior (translation rules, file names, cover handling and so on).

## Layout change

The Windows code used to sit in the repository root `source/`. It is now in `windows/source/`. Install commands that used the old `.../00.PLAUD/source` path must switch to the new path; installs pinned to an older commit SHA with `--ref` keep working.

## License

MIT ([LICENSE](LICENSE)). The official PLAUD npm package, Hermes and each service keep their own terms and licenses.
