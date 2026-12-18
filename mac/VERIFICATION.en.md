# macOS verification record

> 🇰🇷 한국어: [VERIFICATION.md](VERIFICATION.md)

This verifies the changes porting the Windows version ([`../windows/VERIFICATION.md`](../windows/VERIFICATION.md)) to macOS. It distinguishes what was verified from what could not be verified.

## Environment

- macOS, Apple Silicon, Hermes-managed Python 3.14.9 (Hermes environment venv), Node 26.12.1, npm 12.2.2.
- Verification was performed in an **SSH remote session** (launchd `Background` security session). The login Keychain was locked and unavailable in this session.
- Aside Browser 1.26.1126, Aside CLI 1.26.1126.1735 (installed using the official installer script).

## Verified

| Item | Result |
|---|---|
| Plugin offline tests `source/tests` | 155 passed, 3 skipped (Windows-only: 2 junction, 1 OneDrive reparse tag) |
| Kanban offline tests `source/kanban` | 50 passed (including process tree termination on cancellation, crash recovery, and duplicate execution prevention) |
| Isolated installation `source/verify_install.py` | PASS: installed into a temporary Hermes home, `npm install @plaud-ai/mcp@0.3.14`, enabled, recognized new CLI, configured, and completed an actual MCP handshake. No login attempt or modification to an existing Profile |
| GitHub pinned commit installation (`verify_install.py --repo gary3207/Hermes_Plugin_00.PLAUD/mac/source --revision 35b1c83b7900fcbfcc88c2ef50b784145cdc5183 --kanban`, repository name at the time, now `gary3207/00.PLAUD`) | PASS: engine and Kanban installation (payloads identical: 12 and 4), new CLI recognition, configuration, MCP handshake, bundled skill `hermes-plaud-kanban:plaud-kanban-manual-jobs` lookup (macOS), and waiting card does not start automatically. No account login or Import attempt. Commits after this SHA changed documentation only |
| Keychain encryption/decryption | Verified the full `security` CLI path in a temporary Keychain file (without a password): round-trip decryption, rejection of tampering and malformed input, no plaintext exposure, key not exposed in `ps` (using `security -i` standard input), and decryption does not create a new key |
| When Keychain is inaccessible | Stops with `IMAGE_WEB_AUTH_INVALID` without storing plaintext (unit test) |
| Actual Aside CLI call | `aside repl --host local --profile <ID> --json` received a response from actual Aside. Same argument format as used by the plugin |

Before the changes, results on Mac were 3 failures and 25 errors out of 155 plugin tests, and 6 failures and 3 errors out of 50 Kanban tests. Causes were Windows-only APIs (DPAPI, `st_file_attributes`, `hermes.exe`), the Windows containment guard, symbolic-link path (`/var`) validation, and duplicate loading of the `cryptography` module between tests.

## Not verified

- **Actual login Keychain use**: The Keychain was locked in the verification session, so a temporary Keychain file was used instead. Whether the first `hermes plaud image-login` saves and reuses credentials successfully in a normal GUI session needs verification on the user's Mac.
- **Actual PLAUD account Import, translation, cover download, and `image-login`**: Not performed. These paths require account login.
- **Actual Kanban Gateway dispatch** and Desktop card manipulation.
- Actual execution of `verify_live.py`, `retry_failed.py`, and `rename_notes.py`. Only code paths (such as `find_node`) were modified.
- Intel Mac and differences between macOS versions. Text collection uses the same official `@plaud-ai/mcp@0.3.14` as Windows; only npm installation and MCP handshake were verified.
- The classification of failures as Windows-specific was based on test logs and code inspection; Windows regression assurance rests on the fact that this repository change (file move) did not change the code. The code in [`../windows`](../windows) is unchanged apart from the move (only GitHub installation paths in documentation and paths in skill documentation were edited).

## Folder selection feature (mac 1.2.0, windows 1.1.0)

Verification of importing selected My files folders (`hermes plaud folders`).

**Verified**

- Actual account responses confirmed that official MCP `list_files` and `get_file` responses contain no folder information (fields: id, name, created_at, serial_number, start_at, duration). MCP tools also lack a folder listing tool, so the PLAUD web API `/file-app/v4/folders/content` is used.
- The `folders/content` response received by the PLAUD web app in a logged-in Aside was collected read-only (without reading request headers or tokens) to inspect its structure. Folders are `type=1`, recording files are `type=2`, and recordings in folders appear as `on_w_<32hex>` containers whose hex matched MCP recording IDs (33/33). Other `n_…` containers are identified by their inner `file_id` (both `of_…` and `f_…` match MCP IDs).
- The above actual response was replayed into `scan` and compared against an MCP inventory of 40 items. Selecting `Personal` gave 2 items (all matched MCP, 2 requests), selecting `Oracle` gave 39 items (38 MCP + 1 extra file from a recording with two files), and `Personal`+`Oracle` covered all 40 MCP items. A nonexistent folder stops with `FOLDER_NOT_FOUND`.
- Offline tests: 179 Mac engine and 50 Kanban tests passed. New tests (20 in `test_folders.py`, 4 for `folder_content`) use synthetic folder trees to check recursive selection, subpaths, multiple selection, pagination, repeated cursor and duplicate rejection, depth and node limits, one refresh on authentication expiry, unsafe ID rejection, no fallback to importing everything when a selection is set, and `--set`/`--clear` commands.
- The same tests in the Windows copy also passed on this Mac (6 failures had existing Windows-specific causes: absence of DPAPI and OneDrive reparse tag).

**Not verified**

- The path that calls actual `folders/content` with the plugin's workspace token: it could not be run because the Keychain was locked in the verification session. Web app response replay was used instead; it must be checked on this Mac with `hermes plaud folders` (the same token is likely to be accepted because it is in the same `file-app/v4` family as the existing `files/detail`, but this is unconfirmed).
- The `next_cursor` request parameter name (`cursor`): all folders in the actual account fit on one page (300 or fewer), so a next-page request was not observed. Repeated or ignored cursors are designed to stop processing.
- Execution on Windows (including selection of `Oracle` on the work PC) was not performed.

## Local processing (local-sync·local-audio)

**Verified**

- Operated with an actual PLAUD account. As of 2026-12-09, all 46 Summaries across two vaults had `plaud_pipeline: "local-v1"`, and runs from 08 to 11 on 2026-12-17 completed successfully in Kanban.
- Transcription and diarization through LMC (2026-12-17, commit `8dd5585`): synthetic speech produced 12 words and 3 segments in the installed version, and LMC logs showed approvals for `stt` and `nemotron-diar`. No actual recordings were used.
- Through the resident STT server (2026-12-18): a real 29-minute meeting recording (`audio-16k.wav`) was transcribed by `local_stt.transcribe` in 14.7 s with 3,291 words, matching the `transcribe-cli` result in word count and text. Falling back to a one-shot LMC `stt` run when the server is down was checked by tests. All 25 `test_local_pipeline` tests passed.
- Automatic LLM model name selection (2026-12-17, commit `2686b2b`): after port 8081 changed to a server that checks model names (Splash), the fixed name `local` was rejected with 404, leaving 5 summaries pending between 12 and 16. After the fix, it sends the first ID from `/v1/models`; a synthetic request to the actual 8081 server confirmed selection of `Qwen4-35B-A3B` and a normal response.
- Offline tests: 213 Mac engine tests run, 3 skipped, 5 errors (Keychain and login-related environment errors, unchanged from before the fix). Of the 3 new tests (model name selection with a local HTTP server, reporting HTTP error reasons, and server shutdown), 2 were confirmed to fail against the pre-fix code.

**Not verified**

- A complete summary and translation run on actual recordings after the model name fix. The 3 pending summaries will be processed on the next manual run.
- Cases where a model other than the first must be selected on a server hosting multiple models (no configuration key).
- `translation_pending` is not reflected in the Kanban script's exit code, so translation failures may not appear on the card.
