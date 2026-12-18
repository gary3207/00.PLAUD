# Hermes PLAUD → Obsidian (macOS)

> 🇰🇷 한국어: [README.md](README.md)

This is the **macOS version** of the Hermes standalone plugin that manually imports PLAUD Transcripts, all Summaries, and Highlights as source-preserving Markdown. The Windows version is [`../windows`](../windows/README.en.md). There is no automatic time-based scheduling, scheduler, or Hermes Core modification. The optional Kanban connector runs only cards the user moves to Ready.

**Behavior is the same as the Windows version**, including imported content, translation rules, filenames, `YYYY/MM/` folders, `[원문참조]` ("see original") markers, and cover image handling. See [Behavior in the Windows README](../windows/README.en.md#behavior) and subsequent sections for details. This document describes only the differences on macOS. Mac also has a [local processing](#local-processing-transcribe-and-summarize-with-local-models-mac-only-optional) path that transcribes and summarizes PLAUD audio with local models.

## Differences from the Windows version

| Area | Windows | macOS |
|---|---|---|
| Image authentication token storage | Current-user DPAPI | 32-byte AES key stored in login Keychain + AES-256-GCM encryption (`credentials.bin`) |
| Aside CLI path | `%LOCALAPPDATA%\Aside\CLI\current\aside.exe` | `~/.local/bin/aside` (link created by the official installer script) |
| Kanban process isolation | Windows Job Object | Process group from Hermes Core `spawn_server(owned=True)` + `killpg` on cancellation |
| Detached controller | `CREATE_NO_WINDOW` | New session (`start_new_session`) |
| Node/npm discovery | `node_modules/npm` beside `node.exe` on PATH | `node` on PATH, or `~/.hermes/tools/node-*/bin/node` if absent; npm is `lib/node_modules/npm` |
| State path validation | Original path | Checks the path after resolving symbolic links (`resolve()`), allowing links such as `/var` and `~/OneDrive` |
| Exited child processes | Not applicable | Zombies (terminated processes not yet reaped) are not considered alive |

The Kanban skill (`hermes-plaud-kanban:plaud-kanban-manual-jobs`) declares `platforms: [macos]` and loads on macOS.

## Prerequisites

- Hermes Agent (including bundled Python, Node, and npm), an existing Obsidian vault, and the name of an output folder under the vault.
- PLAUD login and Hermes model authentication are separate. Do not provide passwords, verification codes, or tokens in chat.
- **Aside Browser and Aside CLI** (needed only for Summary cover authentication, on first use and reauthentication). Text collection and translation work without Aside.

```text
# After installing and signing in to the Aside app, install the CLI (official docs: https://docs.aside.com/help/developers.md)
curl -fsSL https://releases.aside.com/install.sh | bash
~/.local/bin/aside --version
~/.local/bin/aside account list          # check that it says signed in
~/.local/bin/aside host profiles --host local
```

The installer script creates only `~/.aside/cli` and `~/.local/bin/aside`; it does not use sudo or change shell configuration. It updates them if they already exist.

## Install from GitHub

```text
hermes plugins install gary3207/00.PLAUD/mac/source --no-enable --yes-deps
```

After installation, prepare the runtime with **Python that can import Hermes dependencies**. The macOS system `python3` will not work. The Hermes environment's venv Python is under a hash directory; find it as below (if there are several, use the one currently used by Hermes).

```text
HPY=$(ls -d ~/.hermes/installs/*/environments/*/venv/bin/python | head -1)
HERMES_HOME=~/.hermes PYTHONPATH=~/.hermes/hermes-agent \
  "$HPY" -B ~/.hermes/plugins/hermes-plaud/install_local.py --runtime-only \
  --vault "<absolute vault path>" --output "<output folder under the vault>"
hermes plugins enable hermes-plaud --no-allow-tool-override
hermes plaud status
hermes plaud login
hermes plaud sync
```

`HERMES_HOME` must be the actual home of the Profile to use (`~/.hermes` for the default Profile). `--runtime-only` prepares only the runtime and settings for the same already-installed code; it does not overwrite the code. It uses Hermes model settings, so there is no separate API key.

If npm reports `UNABLE_TO_VERIFY_LEAF_SIGNATURE`, resolve the certificate trust issue first. Do not disable TLS verification.

### Summary cover authentication (optional)

```text
hermes plaud image-login   # needs external Aside signed in to the same PLAUD account; first time and re-auth only
hermes plaud images        # backfill covers of existing Summaries only (no retranslation)
```

- The token is encrypted and stored outside the Vault at `plugin-data/hermes-plaud/web-auth/credentials.bin`, and the encryption key is in the **login Keychain** (`hermes-plaud` / `web-auth-key`). It is tied to this Mac user and Keychain, so run `image-login` again if moving to another device.
- If the Keychain is locked (for example, in an SSH remote session) or access is denied, it stops with `IMAGE_WEB_AUTH_INVALID` **without storing plaintext**. Run it in a normal Mac GUI login session. A Keychain access prompt may appear the first time.
- Delete the key (reset): run `security delete-generic-password -s hermes-plaud -a web-auth-key`, then run `image-login` again.

## Select folders to import (My files)

You can select **only the folders to import from PLAUD My files**. Multiple folders can be selected, including their subfolders. If none are configured, everything is imported as before.

```text
hermes plaud folders                            # list folders and the current selection
hermes plaud folders --set Personal             # only the Personal folder (with subfolders)
hermes plaud folders --set Personal Oracle      # several folders
hermes plaud folders --set "Personal/Subfolder"   # a subfolder as parent/child path
hermes plaud folders --clear                    # import everything again
```

- The selection is saved **per Hermes Profile (computer)**. For example: `Personal` on Mac, `Oracle` on a work PC. The configuration key is `plugins.entries.hermes-plaud.settings.folders`; the `/plaud folders …` chat command is equivalent.
- Folder names are case-insensitive; quote names containing spaces. An unknown name is not saved, and the available folders are listed.
- The official MCP list has no folder information, so folders are read through the PLAUD web API. Therefore, `hermes plaud image-login` is required first. Recordings are selected by matching MCP recording IDs.
- If authentication expires, a folder is missing, or the web API response is abnormal while folders are selected, it **stops rather than importing everything**. Error codes: `IMAGE_WEB_LOGIN_REQUIRED` (rerun image-login), `FOLDER_NOT_FOUND` (check the name), `FOLDER_PAGINATION`, `FOLDER_SCHEMA`, `FOLDER_TREE_TOO_LARGE` (the web API structure may have changed).
- Changing the selection does not delete or move existing notes. Subsequent runs simply do not process recordings outside the selection. Kanban manual runs use the same selection.
- With a folder selection, new notes are saved under `<output folder>/<selected folder path>/YYYY/MM/` (subfolder nesting is kept; when a parent and its child are both selected, the deeper folder wins). Without a selection they go to `<output folder>/YYYY/MM/`. The Windows version uses `YYYY/MM/` even with a selection.
- The `folder_filter` in the `sync` result JSON contains the selected folders, the number of items in the folders (`recordings_in_folders`), the actual target count (`selected`), and the count of items in the folders but not in the MCP list (`not_in_mcp_inventory`). Additional files from recordings containing two or more files may be counted here.
- It depends on the internal PLAUD web API (`/file-app/v4/folders/content`), so maintenance may be needed if the service structure changes.

## Manual Kanban execution (optional)

See the [PLAUD Kanban guide](PLAUD_Kanban_사용안내.en.md). The installation path is `gary3207/00.PLAUD/mac/source/kanban`.

## Local processing: transcribe and summarize with local models (Mac only, optional)

Unlike `sync`, which imports PLAUD Transcripts and Summaries, this separate path downloads recording audio and **transcribes, diarizes, and summarizes it directly using local models on this Mac**. It does not call a cloud model.

| Stage | Used |
|---|---|
| Audio collection | Official MCP `get_file`'s `presigned_url` (no browser required) |
| Transcription | Cohere Transcribe 2 (`transcribe-cli`, including word timestamps) |
| Speaker diarization | Nemotron-3-Diarization |
| Summary and English utterance translation | OpenAI-compatible local LLM server (default `http://127.0.0.1:8081/v1/chat/completions`, Qwen4) |

**Prerequisites**

- `ffmpeg`, `transcribe-cli`, both model files, and an OpenAI-compatible LLM server are required. Default paths are under `~/Hermes/Projects/00.Agent/00.Hermes/source/local-ai` and can be changed using the keys of the same names (`transcribe_cli`, `stt_model`, `diar_model`, `ffmpeg`, `llm_url`, `output`) under `plugins.entries.hermes-plaud.settings.local`.
- Transcription first uses LMC's resident STT server (`127.0.0.1:8090`, `scripts/stt_client.py`); when it is down, `transcribe-cli` runs once under the LMC `stt` profile. Diarization runs under the LMC `nemotron-diar` profile (LMC: `~/Hermes/Projects/00.Agent/00.Local_Model_Control/source`). If the guard refuses, processing stops with `LOCAL_STT_GUARD_REFUSED`; the guard is not bypassed.
- Specify the destination vault for each top-level PLAUD folder. Recordings in unmapped folders are skipped and counted as `unmapped`.

```text
hermes plaud local-config --set Personal="/absolute/path/Personal vault" Oracle="/absolute/path/Oracle vault"
hermes plaud local-config                       # show the current mapping
```

**Run**

```text
hermes plaud local-sync            # new recordings: transcribe, diarize, summarize -> Transcript and Summary notes
hermes plaud local-audio           # save audio and add ▶ play links (local-sync does not attach audio)
hermes plaud speakers              # apply speaker names edited in Obsidian now
```

- Save location: `<vault>/Meeting Minutes/YYYY/MM/<time> - <title> - Transcript.md|Summary.md`. Audio is saved at `<vault>/Meeting Minutes/_audio/YYYY/MM/<recording ID>.mp3` (32 kbps mono, approximately 0.24 MB per minute).
- **Incremental processing:** If both notes exist, the recording is skipped. To process it again, delete both notes and run again. Edited audio in PLAUD is not detected because the list has no duration information.
- **Summary failure:** The Transcript is retained and only the summary is retried on the next run (`summary_pending`).
- **Speaker names:** Editing a property such as `speaker_S1` in the Transcript frontmatter applies it throughout the Transcript and Summary; editing only a line's name changes only that line. Changes are applied when `local-sync`, `local-audio`, or `speakers` runs. If one person was split into multiple speakers, use the same name. To change a specific note only, use `hermes plaud speakers --set "<Transcript path>" S1=Name`.
- **English utterances:** A `> **[한글 번역]** …` ("Korean translation") line is inserted below each English utterance. Already translated utterances are skipped, so existing notes are backfilled on the next run. Failures are recorded in `translation_pending` and do not block the summary.
- **▶ playback links:** These are added to each utterance heading and to times in the Summary's `## 확인 필요` ("needs checking") section. Obsidian's built-in functionality does not support range playback (`#t=start,end`), so the **Media Extended** community plugin is required. Times in `확인 필요` are written by the LLM and may be inaccurate.
- Do not run the existing `sync` in a vault containing local-processing notes. `sync` may treat these notes as its own and rewrite them.

**LLM server and error codes**

For each request, the **first model ID** in the server's `/v1/models` list is selected and sent. There is no need to change the configuration if the server's model name changes. If the server hosts multiple models, the first one is used.

| Code | Meaning |
|---|---|
| `LOCAL_LLM_HTTP_<status code>: <server message>` | The server rejected the request. Example: `LOCAL_LLM_HTTP_404: … model … not found` |
| `LOCAL_LLM_UNAVAILABLE` | Cannot connect to the server or read its response |
| `LOCAL_LLM_EMPTY` | The server returned an empty response |

**Run from Kanban (optional)**

`mac/scripts/plaud-hourly.sh` runs `local-sync` and `local-audio` in sequence and exits with code 1 if the result JSON contains failures or `summary_pending` (because `hermes plaud` exits with code 0 even on failure). `plaud-hourly-stages.json` in the same folder defines the Kanban progress stages. Register the script with the separate **Kanban Job Manager** plugin (`hermes kanban-jobs register --stages-json`), which is not in this repository. Hermes cron runs only scripts in `~/.hermes/scripts/`, so place a link there. Current operation keeps the schedule paused and runs only when the waiting card is moved to Ready. `translation_pending` does not affect the exit code.

## Development and verification

Verification uses synthetic data and a temporary home/board without external account or model calls. Run from this folder (`mac/`) using Hermes venv Python.

```text
HPY=$(ls -d ~/.hermes/installs/*/environments/*/venv/bin/python | head -1)
PYTHONPATH=source:$HOME/.hermes/hermes-agent "$HPY" -B -m unittest discover -s source/tests -v
PYTHONPATH=source/kanban:source:$HOME/.hermes/hermes-agent "$HPY" -B -m unittest discover -s source/kanban -p "test_*.py" -v
# install, enable, CLI recognition and MCP handshake in a temporary Hermes home (no login)
PYTHONPATH=$HOME/.hermes/hermes-agent "$HPY" -B source/verify_install.py
```

Verification results and limitations are in [VERIFICATION.md](VERIFICATION.en.md). `verify_live.py`, `retry_failed.py`, and `rename_notes.py` are the same operational helpers as in the Windows version and have not been run against a real account on Mac.

## License

MIT. See the root [LICENSE](../LICENSE).
