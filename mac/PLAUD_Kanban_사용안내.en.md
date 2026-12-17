# PLAUD Import — manual Kanban execution (macOS)

> 🇰🇷 한국어: [PLAUD_Kanban_사용안내.md](PLAUD_Kanban_사용안내.md)

> This is the macOS version. The Windows version is [`../windows/PLAUD_Kanban_사용안내.md`](../windows/PLAUD_Kanban_사용안내.en.md). Below, `source/...` is relative to this `mac/` folder.

`hermes-plaud-kanban` is a separate plugin that optionally connects to the existing Import engine `hermes-plaud`. It reuses the engine, settings, translation, and cache installed in the same Profile without duplicating the engine. There is no automatic time-based schedule; it runs only waiting cards the user moves to Ready.

> This document covers `sync` Import of the PLAUD source. For running local model processing (`local-sync` and `local-audio`) from Kanban, see [local processing in the README](README.en.md#local-processing-transcribe-and-summarize-with-local-models-mac-only-optional).

## Repository structure

- `source/`: Existing `hermes-plaud` engine and installation and verification helpers.
- `source/kanban/`: Kanban connector plugin `plugin.yaml`, `__init__.py`, `plaud_kanban.py`, and synthetic offline tests.
- `source/kanban/skills/plaud-kanban-manual-jobs/SKILL.md`: Reinstallation, operations, and diagnosis skill registered by the plugin. Look it up as `hermes-plaud-kanban:plaud-kanban-manual-jobs` in a new Hermes session.
- Install the two plugins separately. The existing installation method remains valid if only the engine is needed.
- The Kanban runner places the job process in its own process group using Hermes Core `spawn_server(owned=True)`; Core's owner watcher cleans up the group if the controller disappears. On cancellation, it terminates the entire group and verifies termination using fingerprints (PID + creation time). This was verified in offline tests, but actual Gateway dispatch was not verified.
- It uses the current Hermes native Kanban API and dispatch hook. Recheck the tests below and `plugins doctor` after a Hermes upgrade.

## Installation and reconstruction

First install and enable `hermes-plaud` in the same Profile following the [README](README.en.md), and prepare the vault, output folder, PLAUD login, and model authentication. Use the same Profile's `HERMES_HOME` for each run. Existing account credentials and source cache are not imported from the repository.

Then install the connector plugin in the same Profile.

```text
hermes plugins install gary3207/00.PLAUD/mac/source/kanban --no-enable --yes-deps
hermes plugins enable hermes-plaud-kanban --no-allow-tool-override
hermes plugins doctor hermes-plaud-kanban --ci
hermes plaud-kanban status --board default
```

For exact reconstruction, specify the same verified 40-character commit SHA with `--ref` in both installation commands. These commands target the active Profile; to use another Profile, specify it consistently with `hermes -p <Profile>`.

Run the initial board setup explicitly.

```text
hermes plaud-kanban initialize --board default
hermes plaud-kanban status --board default
```

`initialize` creates only a waiting card and does not start Import. The `on_kanban_dispatch_tick` hook must be loaded in a new process or restarted Gateway to detect a move to Ready. This plugin does not configure Gateway autostart or scheduling. Do not initialize, replace the installation, or disable the plugin while a run is active.

## Run, cancel, and next run

1. **Scheduled waiting:** One `[실행 대기] PLAUD Import` card. No date or wake-up timer.
2. **Manual run:** Move only that card to Ready. The connector claims it and moves it to Running. Do not drag it directly to Running.
3. **Success:** Once verification also passes, it remains as a `[완료]` card in Done.
4. **Failure or partial failure:** It remains as a `[실패]` card in Blocked. Successfully saved notes are retained.
5. **Cancellation:** Move the running card to Blocked or delete it. Cleanup follows confirmation that the actual owned process tree has terminated. Deleting a card removes its board history, but a private run summary is retained separately.
6. **Next run:** After termination and cleanup, one new Scheduled waiting card is created. Do not rerun by moving a previous completed, failed, or cancelled card to Ready.

A new card ID is assigned for each run. Check the current waiting card with the `waiting` value in `status`, and inspect it with `hermes kanban --board default show <waiting-ID> --json` if needed. `plaud-job` is a dedicated assignee lane, not a new Agent Profile.

## Progress, logs, and retention

- New meeting notes are saved under the output folder in `YYYY/MM/` based on the recording date. Example: `Meeting Minutes/2026/10/2026-10-23 09-00-00 - 회의 제목 - Summary.md`. The original timestamp's year and month are preserved; if the date is unknown, notes are saved in `날짜 미상/`. Existing notes are updated in place and are not moved or duplicated automatically.

- The card shows start and end times, total duration, current stage, per-stage times, processing counts, sanitized errors, and the private log location.
- Stages: preparation → list retrieval → source retrieval, translation, and saving for each record → artifact verification. The body is updated only on stage transitions, failure, cancellation, and the final result.
- Time is displayed in minutes and seconds. The run History timetable shows only measured stages and cumulative source retrieval and translation times; unmeasured or unexecuted time rows are omitted. A separate `상세 처리 순서 (조건부 계획)` describes 4 top-level stages and 14 detailed items. Cumulative times are included in the top-level stages, and the processing order is not evidence of actual completion. Details appear only in Description; Result and run Summary remain brief. If the stage of an error differs from the last stage reached, both are shown.
- The journal and per-run summaries and diagnostics are stored in `${HERMES_HOME}/plugin-data/hermes-plaud-kanban/`. Private run data for the latest 100 runs is retained; native history cards are not automatically deleted under this policy.
- Meeting source text, translated text, and credentials are not recorded in diagnostic logs. Do not include state, run data, board DB, authentication, or private vault paths in GitHub or distribution ZIPs.
- Do not judge success solely by the CLI exit code. Check `success: false` in the JSON, the actual card status, `active`, and outcome, failed, and verification_errors in the run summary.
- `tick` and `reconcile` are operational commands that can start or clean up Ready/recovery jobs. Use `status` for a simple status check.

## Actual card processing order

The waiting card and run Description present a nested list: preparation (output path and lock → existing note index), full list retrieval and ID/duplicate checks, per-record processing (source retrieval → change, incomplete, and integrity comparison → skip unchanged or use render cache/conditional translation → text rendering → Summary cover lookup, download, and local embedding → safety checks, atomic save, and filename update), and final reindexing and artifact verification. Covers are checked separately even when text is unchanged. Distinguish the processing plan from the measured timetable; do not estimate unmeasured times or treat omitted rows as proof a step did not run.

## Specific errors and Aside re-login

Recognizable MCP errors are recorded with their code, tool name, safe description, and confirmed HTTP status in per-run `events.jsonl`, `result.json`, `summary.json`, and the card Description. Authentication required is `PLAUD_AUTH_REQUIRED`, rate limiting is `PLAUD_RATE_LIMITED`, and network failure is `PLAUD_NETWORK_ERROR`. Unknown errors retain a generic code to avoid exposing source text or tokens. Past run logs are not changed retroactively.

If a manually started Kanban Job needs PLAUD authentication, it opens an authentication window in external Aside and displays `인증 대기` on the card. When you personally log in and approve with the same PLAUD account, it rechecks the relevant list, source, or image request and continues on the same card. Web folders and Summary covers use authentication separate from the basic MCP login, so a second window may open. It waits approximately 10 minutes per authentication; if it is not completed or the window cannot be opened, the card remains in Blocked as `[인증 보류]` rather than a job failure. To retry, move the new Scheduled waiting card to Ready. Do not send passwords or verification codes in chat.

The Aside OAuth connection reuses the pinned official MCP 0.3.14 SDK. It does not guess the internal structure of other versions. `hermes plaud login --aside` can also be used for manual authentication when needed.

### Original Summary cover authentication

Web authentication takes place in an external Aside using the same account and workspace as the official MCP. When authentication is valid, image URL lookup, download, and token refresh use the API directly without a browser.

Originals are stored under the output folder in `_attachments/YYYY/MM/<recording-ID>/` and locally embedded in the Summary. Use `hermes plaud images` to add only images to existing notes. This command is not a full Import or retranslation. If image authentication expires or the account does not match, reauthenticate with `hermes plaud image-login` as directed; failed Jobs and waiting cards are not automatically rerun. Credentials are stored outside the Vault with AES-GCM encryption using a login Keychain key and are not recovered from Git. If the Keychain is locked (such as in an SSH remote session), processing stops without storing plaintext.

## Translation connection recovery and source preservation

- Summaries are imported from PLAUD and translated, not newly summarized. The `plaud_translation` auxiliary task uses the default model unchanged and separates only the no-output limit, defaulting to 120 seconds. The request timeout is 180 seconds; it is not the same as the total duration of a stream that continues producing meaningful output. The operator's task configuration takes precedence over the registered defaults.
- A transient translation timeout or connection error is recovered only once with a new host facade call. Authentication, permission, and format errors are neither repeatedly called nor hidden. The model, existing 12,000-character splitting threshold, and successful cache identity are unchanged.
- If recovery fails, source text and available translations are retained, and incomplete units are marked `[원문참조]`. The note frontmatter remains `plaud_translation: "incomplete-transport"`, the body contains `번역 미완료`, and the JOB remains failed/partially failed. Incomplete material is not put in the successful translation/render cache, and that translation is completed on the next manual run.
- `${HERMES_HOME}/plugin-data/hermes-plaud/translation-events.jsonl` records only attempt number, request character count, duration, and whether it was a retry. It does not record source text, translations, credentials, or arbitrary server error messages. It does not instrument detailed first-output or output-stall times.

## Offline verification

Run from the `mac/` folder using venv Python with Hermes dependencies (see [README](README.en.md#development-and-verification)).

```text
HPY=$(ls -d ~/.hermes/installs/*/environments/*/venv/bin/python | head -1)
PYTHONPATH=source:$HOME/.hermes/hermes-agent "$HPY" -B -m unittest discover -s source/tests -v
PYTHONPATH=source/kanban:source:$HOME/.hermes/hermes-agent "$HPY" -B -m unittest discover -s source/kanban -p "test_*.py" -v
```

Kanban tests use disposable boards and vaults in `source/kanban/test-sandboxes/` and synthetic workers. The engine is loaded from the repository's `source/` and does not depend on personal installation paths. Tests do not perform actual account login, PLAUD network access, or model calls.

Coverage includes preventing automatic Scheduled execution, manual Ready start, migration of existing Blocked waiting cards, cancellation, deletion and child-process termination, prevention of duplicate runs and waiting cards, crash recovery, protection against overwriting past runs, conflicts between nonzero exit and success summary, retention of partial successes, artifact hash checks, and Windows file replacement retries. Do not interpret this as exhaustive verification of real account Import or Desktop drag behavior.
