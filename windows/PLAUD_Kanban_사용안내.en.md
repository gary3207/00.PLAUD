# PLAUD Import — Manual Kanban execution

> 🇰🇷 한국어: [PLAUD_Kanban_사용안내.md](PLAUD_Kanban_사용안내.md)

`hermes-plaud-kanban` is a separate, optional companion plugin for the existing `hermes-plaud` Import engine. It reuses the engine, settings, translation and cache installed in the same Profile without duplicating the engine. There is no automatic scheduling; it runs only waiting cards moved to Ready by the user.

## Repository structure

- `source/`: the existing `hermes-plaud` engine and installation and verification helpers.
- `source/kanban/`: the Kanban companion plugin's `plugin.yaml`, `__init__.py`, `plaud_kanban.py` and synthetic offline tests.
- `source/kanban/skills/plaud-kanban-manual-jobs/SKILL.md`: the reinstallation, operation and diagnostics skill registered by the plugin. Access it as `hermes-plaud-kanban:plaud-kanban-manual-jobs` in a new Hermes session.
- Install the two plugins separately. The existing installation method remains valid if only the engine is needed.
- The Kanban runner relies on Windows process-tree isolation. Execution on Linux/macOS has not been validated as supported, and the execution step fails on non-Windows systems.
- It uses the current Hermes native Kanban API and dispatch hook. After upgrading Hermes, check the tests below and `plugins doctor` again.

## Installation and reconstruction

First, follow the [README](README.en.md) to install and enable `hermes-plaud` in the same Profile and prepare the vault, output folder, PLAUD login and model authentication. Use the same Profile's `HERMES_HOME` for each run. Existing account authentication and source caches are not imported from the repository.

Then install the companion plugin in the same Profile.

```text
hermes plugins install gary3207/00.PLAUD/windows/source/kanban --no-enable --yes-deps
hermes plugins enable hermes-plaud-kanban --no-allow-tool-override
hermes plugins doctor hermes-plaud-kanban --ci
hermes plaud-kanban status --board default
```

For exact reconstruction, specify the same verified 40-character commit SHA with `--ref` in both installation commands. These commands target the active Profile; to use another Profile, specify it consistently with `hermes -p <Profile>`.

Explicitly initialize the board for the first time.

```text
hermes plaud-kanban initialize --board default
hermes plaud-kanban status --board default
```

`initialize` only creates a waiting card; it does not start an Import. The `on_kanban_dispatch_tick` hook must be loaded in a new process or restarted Gateway to detect a move to Ready. This plugin does not configure Gateway autostart or scheduling. Do not initialize, replace the installation or disable the plugin while a run is in progress.

## Running, cancellation and the next run

1. **Scheduled waiting:** One `[실행 대기] PLAUD Import` card. No date or wake-up timer.
2. **Manual execution:** Move only that card to Ready. The companion plugin claims it and moves it to Running. Do not drag it directly to Running.
3. **Success:** After verification passes, the card remains in Done as `[완료]`.
4. **Failure or partial failure:** The card remains in Blocked as `[실패]`. Successfully saved notes are retained.
5. **Cancellation:** Move the running card to Blocked or delete it. Cleanup follows confirmation that the actual owning process tree has terminated. Deleting the card removes its board history, but a private run summary is retained separately.
6. **Next run:** After termination and cleanup, one new Scheduled waiting card is created. Do not rerun previous completed, failed or cancelled cards by moving them to Ready.

A new card ID is assigned for each run. Check the current waiting card using the `waiting` value in `status`, and inspect it with `hermes kanban --board default show <waiting-ID> --json` if needed. `plaud-job` is a dedicated assignee lane, not a new Agent Profile.

## Progress, logs and retention

- New meeting notes are saved under the output folder in `YYYY/MM/` according to the recording date. Example: `Meeting Minutes/2026/10/2026-10-23 09-00-00 - 회의 제목 - Summary.md`. The year and month of the original time are retained; if the date is unknown, notes are saved under `날짜 미상/`. Existing notes are updated in place, not automatically moved or duplicated.

- Cards show start and end times, total duration, current stage, per-stage times, processing counts, sanitized errors and private log locations.
- Stages: preparation → inventory retrieval → source retrieval, translation and saving per record → artifact verification. The body is updated only at stage transitions, failure, cancellation and final result.
- Times are displayed in minutes and seconds. The run History timetable shows only measured stages and cumulative source-retrieval and translation times; unmeasured or unexecuted time rows are omitted. A separate `상세 처리 순서 (조건부 계획)` describes 4 top-level stages and 14 detailed items. Cumulative times are included in their parent stages, and the processing order is not evidence of actual completion. Details are kept only in Description; Result and run Summary remain brief. If the error stage differs from the last reached stage, both are shown.
- Journals and per-run summaries and diagnostics are stored in `${HERMES_HOME}/plugin-data/hermes-plaud-kanban/`. Private data for the most recent 100 runs is retained; native history cards are not automatically deleted by this policy.
- Meeting source text, translations and credentials are not recorded in diagnostic logs. Do not include status, run data, board DB, authentication or private vault paths in GitHub or distribution ZIPs.
- Do not judge success from the CLI exit code alone. Check `success: false` in the JSON, the actual card state, `active`, and the run summary's outcome, failed and verification_errors.
- `tick` and `reconcile` are operational commands that may start or clean up Ready/recovery jobs. Use `status` for a simple status check.

## Actual processing order on the card

Waiting cards and run Description show a nested list: preparation (output path and lock → existing-note index), full inventory retrieval and ID/duplicate checks, per-record processing (source retrieval → change/incomplete/integrity comparison → skip unchanged or use render cache/conditional translation → text rendering → Summary cover retrieval, download and local embedding → safety checks, atomic save and filename update), and final reindexing and artifact verification. Covers are checked separately even when text is unchanged. Distinguish the processing plan from the measured timetable; do not estimate unmeasured times or treat omitted rows as proof that work was not performed.

## Specific errors and Aside reauthentication

Recognizable MCP errors are recorded with their code, tool name, safe description and confirmed HTTP status in per-run `events.jsonl`, `result.json`, `summary.json` and the card Description. Authentication required is `PLAUD_AUTH_REQUIRED`, rate limiting is `PLAUD_RATE_LIMITED`, and network failure is `PLAUD_NETWORK_ERROR`. Unknown errors retain a generic code to avoid exposing source text or tokens. Past run logs are not changed retroactively.

When a Job started manually in Kanban requires PLAUD authentication, an authentication window opens in external Aside and the card shows `인증 대기`. After the user directly signs in and approves with the same PLAUD account, the relevant inventory, source and image retrieval is checked again and the same card continues. Web folders and Summary covers use authentication separate from the basic MCP login, so a second window may open. Each authentication waits about 10 minutes; if it is not completed or the window cannot open, the card remains in Blocked as `[인증 보류]` rather than a business failure. To retry, move the new Scheduled waiting card to Ready. Do not send passwords or authentication codes in chat.

The Aside OAuth connection reuses the pinned official MCP 0.3.14 SDK. Internal structures of other versions are not guessed. `hermes plaud login --aside` can also be used for manual authentication when needed.

### Summary original cover authentication

Web authentication takes place in external Aside using the same account and workspace as the official MCP. While authentication is valid, image URL retrieval, download and token refresh use the API directly without a browser.

Originals are saved under `_attachments/YYYY/MM/<recording-ID>/` in the output folder and embedded locally in the Summary. Use `hermes plaud images` to backfill only images in existing notes. This command is not a full Import or retranslation. If image authentication expires or the account mismatches, follow the instructions to reauthenticate with `hermes plaud image-login`; failed Jobs or waiting cards are not automatically rerun. Credentials are encrypted with per-Windows-user DPAPI outside the Vault and are not restored from Git.

## Translation connection recovery and source preservation

- Summary imports and translates the PLAUD original; it does not produce a new summary. The `plaud_translation` auxiliary task uses the default model unchanged, with only its no-output limit separated to a default of 120 seconds. The request timeout is 180 seconds, which is not the same as the total duration of a stream that continues producing meaningful output. Operator configuration for the task takes precedence over the registered default.
- Transient translation timeout/connection errors are recovered once using a new host facade call. Authentication, permission and format errors are not repeatedly called or hidden. The model, existing 12,000-character chunking threshold and successful cache identity remain unchanged.
- If recovery fails, source text and available translations are retained and incomplete units are marked `[원문참조]`. The note frontmatter remains `plaud_translation: "incomplete-transport"`, the body shows `번역 미완료`, and the JOB remains failed/partially failed. Incomplete material is not added to the successful translation/render cache; the missing translation is completed on the next manual run.
- `${HERMES_HOME}/plugin-data/hermes-plaud/translation-events.jsonl` records only attempt number, request character count, duration and whether a retry occurred. Source text, translations, credentials and arbitrary server error messages are not recorded. It does not instrument detailed timing of first output or output stalls.

## Offline verification

Run from the repository root with a managed Python that can use the Hermes module and dependencies.

```text
PYTHONPATH=source python -B -m unittest discover -s source/tests -v
PYTHONPATH=source/kanban python -B -m unittest discover -s source/kanban -p "test_*.py" -v
```

Kanban tests use disposable boards and vaults in `source/kanban/test-sandboxes/` and synthetic workers. The engine is loaded from the repository's `source/` and does not depend on a personal installation path. Tests do not log in to real accounts or call the PLAUD network or a model.

Coverage includes preventing automatic Scheduled execution, manual Ready start, migration of existing Blocked waiting cards, cancellation/deletion/child-process termination, prevention of duplicate runs and waiting cards, crash recovery, protection against overwriting past runs, conflicts between nonzero exit and a success summary, retention of partial successes, artifact hash checks and Windows file replacement retries. Do not interpret this as exhaustive verification of real-account Import or Desktop drag behavior.
