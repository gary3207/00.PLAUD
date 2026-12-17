# Verification

> 🇰🇷 한국어: [VERIFICATION.ko.md](VERIFICATION.ko.md)

## 2026-11-16 original Summary images and direct workspace API

- Summary-card originals are stored below the configured Vault output folder's `_attachments/YYYY/MM/<record-id>/` and embedded locally. Source text, Korean translations, successful text/translation caches and existing note locations remain preserved. Image-only backfill is separate from Import and translation.
- Normal image URL resolution, download and token refresh use direct HTTPS. Initial authentication and explicit reauthentication use the external Aside browser to obtain newly issued workspace credentials; existing browser cookies, localStorage and saved tokens are not extracted. Credentials are encrypted with current-user Windows DPAPI outside the Vault and are never part of Git or the source ZIP.
- The final Windows offline engine suite ran 152 tests with zero failures/errors and one skipped symlink-privilege test; the actual junction test passed. Independent security review found no confirmed P1/P2 issue and independently reran the same suite. The earlier media-stage connector suite passed 48 tests; that is not a new connector-suite run for the API delta.
- The API candidate passed native plugin validation and Doctor. Its 12 production files matched the installed payload. Authorized live checks separately established fresh workspace issuance, direct refresh, exact card mapping, original-image byte equality and installed image-only repeats with browser/subprocess, MCP and model callbacks forbidden. The actual image-only CLI repeat also succeeded. Existing notes, images, caches and connector/journal state were preserved.
- Image resolution requires an exact recording/card mapping and retains the single-distinct-card restriction. Redirects, identity mismatches and malformed responses fail closed; ordinary image processing has no browser fallback. This relies on PLAUD's internal Web API rather than a promised public media API, so endpoint changes, refresh expiry or SSO can require maintenance or `hermes plaud image-login`.
- Publication excludes private images, live identifiers, authentication, operation evidence and Vault contents. This publication does not rerun full Import/translation, replace installed plugins, move cards, change schedules or rewrite earlier releases. Fresh-machine installation and long-term refresh/SSO behavior remain unverified.

## 2026-10-23 year/month folders

- New notes route through the shared filename/date parser into `YYYY/MM/`; unknown dates use `날짜 미상/`. Source wall-clock dates and existing-note locations are retained. Recursive indexing and final Kanban verification recognize organized notes without a second index or cache-identity change.
- The optional `source/rename_notes.py --folders` migration preserves filenames, contents and modification times, verifies a private ZIP backup before moving, rejects conflicting destinations, and has a zero-change repeat. Normal imports do not automatically relocate old notes.
- The Windows offline engine suite passed 74 tests and the connector suite passed 45 tests. New checks cover ISO offsets, UTC epoch seconds/milliseconds, creation-date fallback, unknown dates, new-note routing, existing flat-note preservation and backed-up one-time migration/reindex/repeat. Tests use synthetic data and disposable vaults; no account or model request is needed.
- The installed engine's bytes were independently compared with the maintained source; a synthetic installed-engine save/repeat and an explicitly authorized local-note migration were verified separately. Private meeting data, migration manifests, backups and operation logs are not part of this source publication. This update does not run Import, replace the live plugin, change GitHub visibility or rewrite earlier release assets. Fresh-machine/online npm installation and live account import remain unverified for this revision.

## 2026-10-22 current fixes and actual-order presentation

- Fresh publication readback identifies the repository as `gary3207/Hermes_Plugin_00.PLAUD`, default branch `main`, currently public. Repository visibility was not changed by this update; older private-repository statements below are historical results.
- Verified an exact Git-index snapshot on Windows with Hermes's managed Python: 71 engine tests and 45 connector tests passed, with no skipped tests. Fixtures cover literal `f_` IDs through provider/transport/storage/repeat discovery, constant-only MCP diagnostics, the pinned SDK's offline Aside OAuth contract, task registration, bounded facade recovery, incomplete-source preservation and later repair, Highlights absence, and actual-order card presentation without fabricated child timings.
- Native `plugins validate --json` returned `ok: true` for both `source` and `source/kanban`; both explicit-path Plugin Doctor checks passed discovery/import/registration. The native install guard reported `safe` and allowed installation for both subtrees without overrides. Private Hermes API imports remain compatibility warnings; this is not a public-API-only plugin. The host's separate source-update warning was not repaired by this maintenance.
- Connector tests explicitly isolate `HERMES_KANBAN_HOME`, clear inherited DB/workspace/attachment pins, and assert the resolved DB stays inside the disposable home. Error-detail tests locate the checked-in engine independently of test order, and presentation fixtures do not assume the host uses Korea's timezone.
- The existing source ZIP builder produced 40 allowlisted members. ZIP CRC/member names and every member's bytes were read back against the candidate. No credentials, private evidence, authentication/runtime state, meeting data, board DB, journals or test sandboxes are shipped. The local operator-only historical-card refresh helper is intentionally outside this publication.
- Production Python modules and manifests match the installed payload after newline normalization; portable operating guidance adds the actual processing plan and preserves the fetched repository-owner correction. The engine remains based on manifest v1.0.1 and the connector on v1.0.0; pin the exact commit rather than assuming old release ZIPs include these fixes.
- This source publication does not replace live plugins, run Import/login/model calls, refresh live cards or rewrite prior releases. Current-payload remote reinstall/npm bootstrap, fresh-OS installation, Desktop UI behavior and translation semantics were not exercised. Historical installation results below apply only to their recorded revisions, not automatically to this candidate.

## 2026-10-12 current configuration and bundled operating Skill

- Compared repository HEAD and remote main with the enabled default-profile plugins. Engine payload (7 files) was identical. The connector's newer duration formatting, record-operation timings, full stage rows and concise Result/Summary publication were missing from the repository and have been synchronized; the adapter implementation now matches the installed file byte-for-byte.
- Reran 53 engine and 35 connector offline tests successfully under Hermes's managed Python on Windows, using disposable native boards and synthetic workers. Coverage includes operation timings, minute/second display, unreported historical timings, concise native completion fields and recovery without a duplicate completion event.
- Bundled the portable `plaud-kanban-manual-jobs` operating Skill with native registration, including its trigger description. The disposable-plugin test verifies registration and the actual Skill file; the exact-commit reinstall helper additionally resolves the qualified Skill through a fresh enabled/discovered PluginManager and compares its full content.
- The explicit connector production payload passed native Plugin Doctor and validation with a safe security scan and no core override. The ZIP allowlist and GitHub reinstall helper include the bundled Skill.
- Existing private authentication, notes, model settings, live board and installed plugins are not changed by this repository synchronization. The engine remains v1.0.1 and the connector keeps its existing v1.0.0 manifest version; pin the exact repository commit for this synchronized configuration. Earlier release tags/engine ZIPs remain unchanged.
- GitHub readback confirms the private repository's current name is `gary3207/Hermes_Plugin_00.PLAUD`; current installation instructions use that name.
- Actual exact-commit GitHub installation at `d6e684f12c0d6cf65ba374e41b3a4eba62a7f128` passed in a disposable home: engine 7 files and connector 4 files byte-equal, fresh CLI/configuration, real MCP handshake, Plugin Doctor, native qualified Skill content resolution, and a Scheduled waiting card with no run or automatic start.
- The initial online npm bootstrap timed out. A bounded npm ping identified `UNABLE_TO_VERIFY_LEAF_SIGNATURE`; `--use-system-ca` also failed. The successful isolated bootstrap used command-scoped `npm_config_offline=true` and the cached fixed package/dependencies, without disabling TLS validation or copying the current Profile's runtime/authentication. Fresh-machine online download remains unverified until that environment's certificate trust works. Verification-created processes were stopped; no business Import ran.
- Live account Import, Desktop interactions, a fresh OS and Linux/macOS are not exercised by this maintenance. Use the exact-commit reinstall command below for the actual published payload; do not treat offline tests as live account validation.

## 2026-10-10 repository synchronization: optional Kanban companion

- The Import engine's production payload remains identical to v1.0.1. The separate `source/kanban` production payload matches the currently installed manual Kanban connector; it does not fork the business engine.
- Reran 53 engine offline tests and 34 companion offline tests on this Windows host using Hermes's managed Python. All passed. Companion tests use the checked-in engine, not a personal installed-plugin path, and disposable native boards/vaults with synthetic workers.
- The first exact-commit installation was blocked by the native security scanner's high-severity dynamic `os` import finding in a synthetic worker. Replaced that expression with explicit `import os`, added a native install-guard regression test and reran the suite. Both plugin directories now receive the native scanner's `safe` verdict and allow decision without `--force` or disabling scanning; normal subprocess findings remain visible.
- Companion Plugin Doctor passed manifest/import/registration with one dispatch hook and zero tools.
- Exact-commit GitHub installation of both plugins at `6a33f48f5514f25429629d3460de246b8b880376` passed in a disposable Hermes home: engine payload 7 files and companion payload 3 files byte-equal, fresh CLI/configuration, real MCP handshake, Plugin Doctor and Scheduled wait with no run or automatic start. The local verification helper was corrected to consume the native CLI's `task`/`runs` JSON envelope, rather than assuming a flat task with a `current_run_id` field. No authentication or account Import was attempted, and the existing Profile was not modified.
- The source ZIP builder includes the guide and explicitly allowlisted companion source/tests. ZIP extraction/content readback passed; authenticated data, board state, journals, test sandboxes, private evidence and credentials are excluded.
- This synchronization does not perform a live PLAUD Import, alter the existing board, change other scheduled jobs or replace the live plugin. Previous v1.0.0/v1.0.1 releases are preserved. A repository installation that includes the companion requires both subdirectory installs.
- For exact-commit reinstall verification use `source/verify_install.py --repo gary3207/Hermes_Plugin_00.PLAUD/source --revision <40-character SHA> --kanban` under Hermes's managed Python with `PYTHONPATH=source`. It installs both plugins in a disposable home, bootstraps the real npm/MCP runtime without login, verifies payload bytes and CLI discovery, and checks that an initialized Scheduled card does not start. It never copies the current account's authentication or private state.

## v1.0.1 readable filenames

- 53 offline tests pass, including readable date/time/title/kind naming, lossless legacy rename, unchanged repeat without translation, missing-note cache recovery, changed title rename without duplicates, forbidden characters/length limits, unrelated-note collision protection, duplicate ownership rejection and backed-up offline migration.
- Filename-only migration leaves original note bytes, translation markers and modification times intact. Full source titles/IDs remain in the note. No guessed timezone conversion is applied.
- Actual owned notes were migrated with a verified private ZIP backup, then read back byte-for-byte with unchanged modification times and translation markers. No PLAUD or model call was needed for the rename operation.
- The post-migration live repeat passed with no model calls, no content/mtime changes and no import errors. Missing-file recovery was replayed in a disposable private vault and remained byte-identical.
- Independent pre-publication review found no introduced blocking security or logic issues and reran all 53 offline tests successfully. The actual v1.0.1 ZIP was extracted and its isolated bootstrap, enablement, fresh CLI discovery, configuration and real MCP handshake passed without copying authentication or modifying the existing Profile.

## v1.0.0 baseline verification

Validated on Windows using Hermes's managed Python 3.14 environment and the official `@plaud-ai/mcp@0.3.14` stdio runtime.

## Verified locally

- 48 offline unittest checks passed.
- Source preservation, full-translation rendering, reference-marker fallback, cache reuse, page traversal, numeric/date metadata boundaries and transport error handling.
- A single changed artifact updates while unchanged neighbors retain their bytes and modification times.
- A missing output is recreated from the render cache without another translation call.
- Existing unowned destinations and changes made during translation are protected.
- A matching installed plugin can be configured through `--runtime-only` without payload changes; mismatched/missing payloads are rejected.
- A fresh isolated Hermes home was created without copying account authentication or user configuration. Actual npm bootstrap, plugin enablement, new CLI discovery, configuration readback and real MCP initialization/tool discovery passed. No login was attempted in the isolated home.
- A live read-only repeat checked that all previously imported available artifacts were unchanged, with no model calls and no file byte or mtime changes. A new account record was imported separately, then the repeat check passed. Private account IDs, content and detailed reports are intentionally not published.
- A real artifact was replayed in a disposable private vault to verify byte-identical missing-output recovery; no user's note was deleted for this test.
- Independent pre-publication review found no blocking security or logic issues and reran all 48 offline tests successfully.
- The actual delivery ZIP was extracted and its local bootstrap was exercised successfully in a fresh isolated Hermes home.
- GitHub pinned install from `gary3207/Hermes_Plugin_00.PLAUD/source` at `d7322ca12a0bed1b35af6242cc0c8a7db26fc692` passed in a fresh isolated Hermes home: downloaded payload readback (7 files), runtime-only bootstrap, plugin enablement, fresh CLI discovery, configuration and real MCP initialization/tool discovery. No account login was attempted in that isolated home.

## Boundaries

- Translation semantics are unreviewed; uncertain units carry `[원문참조]`. The originals remain available.
- Live PLAUD records were not edited to test changes. Changed-source behavior was exercised with explicitly synthetic offline fixtures.
- Linux/macOS and a completely new operating-system installation have not been tested. The isolated install uses the existing host's Hermes Python and Node/npm.
- A successful process exit alone is not a clean import result: inspect `failed` and `pending` in the actual execution report.
- Empty/unavailable Highlights are not fabricated.
- GitHub verification proves installation of the published plugin on the existing Windows host, not a fresh OS install or transfer of PLAUD/model authentication. New installations still need their own credentials.

## v1.1.0 폴더 선택 (Windows에서 아직 실행하지 않음)

My files 폴더를 골라 가져오는 `hermes plaud folders`를 추가했습니다(공통 코드, 설명은 README의 「가져올 폴더 선택」). Windows 머신에서는 실행하지 않았습니다. 플랫폼 중립 로직의 테스트는 macOS에서 통과했고(`test_folders.py`, `folder_content` 테스트), 세부 검증과 한계는 [`../mac/VERIFICATION.md`](../mac/VERIFICATION.md)의 「폴더 선택 기능」에 있습니다. 회사 PC에서 `hermes plaud image-login` 후 `hermes plaud folders`로 `Oracle` 선택을 확인해야 합니다.
