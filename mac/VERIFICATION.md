# macOS 검증 기록

> 🇺🇸 English: [VERIFICATION.en.md](VERIFICATION.en.md)

Windows 버전([`../windows/VERIFICATION.md`](../windows/VERIFICATION.md))을 macOS로 옮긴 변경에 대한 검증입니다. 검증한 것과 검증하지 못한 것을 구분합니다.

## 환경

- macOS, Apple Silicon, Hermes 관리 Python 3.14.9 (Hermes 환경 venv), Node 26.12.1, npm 12.2.2.
- 검증은 **SSH 원격 세션**(launchd `Background` 보안 세션)에서 수행했습니다. 이 세션에서는 로그인 Keychain이 잠겨 있어 사용할 수 없었습니다.
- Aside Browser 1.26.1126, Aside CLI 1.26.1126.1735 (공식 설치 스크립트로 설치).

## 확인한 것

| 항목 | 결과 |
|---|---|
| 플러그인 오프라인 테스트 `source/tests` | 155개 통과, 3개 skip (Windows 전용: junction 2, OneDrive reparse tag 1) |
| Kanban 오프라인 테스트 `source/kanban` | 50개 통과 (취소 시 프로세스 트리 종료·crash 복구·중복 실행 방지 포함) |
| 격리 설치 `source/verify_install.py` | PASS: 임시 Hermes home에 설치, `npm install @plaud-ai/mcp@0.3.14`, 활성화, 새 CLI 인식, 설정, 실제 MCP handshake. 로그인 시도 없음, 기존 Profile 수정 없음 |
| GitHub 고정 commit 설치 (`verify_install.py --repo gary3207/Hermes_Plugin_00.PLAUD/mac/source --revision 35b1c83b7900fcbfcc88c2ef50b784145cdc5183 --kanban`, 당시 저장소 이름이며 현재는 `gary3207/00.PLAUD`) | PASS: 엔진·Kanban 설치(payload 12·4개 동일), 새 CLI 인식, 설정, MCP handshake, 번들 스킬 `hermes-plaud-kanban:plaud-kanban-manual-jobs` 조회(macOS), 대기 카드가 자동 시작되지 않음. 계정 로그인·Import 시도 없음. 이 SHA 이후 commit은 문서만 변경 |
| Keychain 암·복호화 | 임시(비밀번호 없는) Keychain 파일에서 `security` CLI 경로 전체 검증: 왕복 복호화, 변조·비정상 입력 거부, 평문 미노출, 키가 `ps`에 노출되지 않음(`security -i` 표준입력 사용), 복호화는 키를 새로 만들지 않음 |
| Keychain 접근 불가 시 | 평문 저장 없이 `IMAGE_WEB_AUTH_INVALID`로 중단 (단위 테스트) |
| Aside CLI 실제 호출 | `aside repl --host local --profile <ID> --json` 이 실제 Aside에서 응답. 플러그인이 쓰는 인자 형식과 동일 |

수정 전 Mac에서의 결과는 플러그인 155개 중 실패 3·에러 25, Kanban 50개 중 실패 6·에러 3이었습니다. 원인은 Windows 전용 API(DPAPI, `st_file_attributes`, `hermes.exe`), Windows 컨테인먼트 가드, 심볼릭 링크 경로(`/var`) 검사, 테스트 간 `cryptography` 모듈 이중 로드였습니다.

## 검증하지 못한 것

- **로그인 Keychain 실사용**: 검증 세션에서 Keychain이 잠겨 있어 임시 Keychain 파일로 대체했습니다. 일반 GUI 세션에서 첫 `hermes plaud image-login`이 정상 저장·재사용되는지는 사용자 Mac에서 확인이 필요합니다.
- **실제 PLAUD 계정 Import·번역·표지 다운로드·`image-login`**: 수행하지 않았습니다. 계정 로그인이 필요한 경로입니다.
- **Kanban 실제 Gateway dispatch**와 Desktop 카드 조작.
- `verify_live.py`, `retry_failed.py`, `rename_notes.py` 실제 실행. 코드 경로(`find_node` 등)만 수정했습니다.
- Intel Mac, macOS 버전별 차이. 텍스트 수집은 Windows와 같은 공식 `@plaud-ai/mcp@0.3.14`를 쓰며, npm 설치와 MCP handshake까지만 확인했습니다.
- 실패를 Windows 전용 원인으로 분류한 판단은 테스트 로그와 코드 확인에 근거하며, Windows 환경에서의 회귀는 이 저장소 변경(파일 이동)에서 코드를 바꾸지 않았다는 점으로 갈음합니다. [`../windows`](../windows)의 코드는 이동 외 변경이 없습니다(문서의 GitHub 설치 경로와 스킬 문서의 경로 표기만 수정).

## 폴더 선택 기능 (mac 1.2.0, windows 1.1.0)

My files 폴더를 골라 가져오는 기능(`hermes plaud folders`)에 대한 검증입니다.

**확인한 것**

- 공식 MCP `list_files`·`get_file` 응답에는 폴더 정보가 없음을 실제 계정 응답으로 확인했습니다(필드: id, name, created_at, serial_number, start_at, duration). MCP 도구에도 폴더 목록 도구가 없어 PLAUD 웹 API `/file-app/v4/folders/content`를 사용합니다.
- 로그인된 Aside의 PLAUD 웹앱이 받은 `folders/content` 응답을 읽기 전용으로 수집해(요청 헤더·토큰은 읽지 않음) 구조를 확인했습니다. 폴더는 `type=1`, 녹음 파일은 `type=2`이고, 폴더 안의 녹음은 `on_w_<32hex>` 컨테이너로 나타나며 그 hex가 MCP 녹음 ID와 일치했습니다(33/33). 그 외 `n_…` 컨테이너는 안쪽의 `file_id`로 식별합니다(`of_…`/`f_…` 모두 MCP ID와 일치).
- 위 실제 응답을 `scan`에 재생해 MCP 인벤토리 40건과 대조했습니다. `Personal` 선택은 2건(전부 MCP와 일치, 요청 2회), `Oracle` 선택은 39건(MCP 38 + 파일이 둘인 녹음의 추가 파일 1), `Personal`+`Oracle`은 MCP 40건을 빠짐없이 덮습니다. 없는 폴더는 `FOLDER_NOT_FOUND`로 중단합니다.
- 오프라인 테스트: Mac 엔진 179개·Kanban 50개 통과. 새 테스트(`test_folders.py` 20개, `folder_content` 4개)는 합성 폴더 트리로 재귀 선택, 하위 경로, 다중 선택, 페이지네이션, 반복 cursor·중복 거부, 깊이·노드 한도, 인증 만료 시 1회 갱신, 안전하지 않은 ID 거부, 선택 시 전체 가져오기로 되돌아가지 않음, `--set`/`--clear` 명령을 확인합니다.
- Windows 복사본의 같은 테스트도 이 Mac에서 통과했습니다(실패 6건은 기존의 Windows 전용 원인: DPAPI 부재, OneDrive reparse tag).

**검증하지 못한 것**

- 플러그인의 워크스페이스 토큰으로 실제 `folders/content`를 호출하는 경로: 검증 세션에서 Keychain이 잠겨 있어 실행하지 못했습니다. 웹앱 응답 재생으로 대신했으며, 이 Mac에서 `hermes plaud folders`로 확인해야 합니다(기존 `files/detail`과 같은 `file-app/v4` 계열이라 같은 토큰이 허용될 가능성이 높지만 확인되지 않았습니다).
- `next_cursor` 요청 인자 이름(`cursor`): 실제 계정의 폴더는 모두 한 페이지(300개 이하)여서 다음 페이지 요청을 관찰하지 못했습니다. 반복·무시되는 cursor는 중단하도록 되어 있습니다.
- Windows에서의 실행(회사 PC의 `Oracle` 선택 포함)은 하지 못했습니다.

## 로컬 처리 (local-sync·local-audio)

**확인한 것**

- 실제 PLAUD 계정으로 운영했습니다. 2026-12-09 기준 두 vault의 Summary 46건이 모두 `plaud_pipeline: "local-v1"`이었고, 2026-12-17 08~11시 실행은 Kanban에서 성공으로 끝났습니다.
- 전사·화자 분리의 LMC 경유(2026-12-17, commit `8dd5585`): 설치본에서 합성 음성으로 12단어·3구간을 얻었고, LMC 로그에 `stt`·`nemotron-diar` 승인이 남았습니다. 실제 녹음은 쓰지 않았습니다.
- 상주 STT 서버 경유(2026-12-18): 실제 29분 회의 녹음(`audio-16k.wav`)을 `local_stt.transcribe`로 14.7초에 변환해 단어 3,291개를 얻었고, 기존 `transcribe-cli` 결과와 단어 수·본문이 같았습니다. 서버가 꺼졌을 때 LMC `stt` 일회성 실행으로 넘어가는 것은 테스트로 확인했습니다. `test_local_pipeline` 25개 통과.
- LLM 모델 이름 자동 선택(2026-12-17, commit `2686b2b`): 8081이 모델 이름을 검사하는 서버(Splash)로 바뀐 뒤 `local`이라는 고정 이름이 404로 거부되어, 12~16시 5회 요약이 보류됐습니다. 수정 후 `/v1/models`의 첫 ID를 보내며, 실제 8081 서버에 합성 요청을 보내 `Qwen4-35B-A3B` 선택과 정상 응답을 확인했습니다.
- 오프라인 테스트: Mac 엔진 213개 실행, 3개 skip, 오류 5건(Keychain·로그인 관련 환경 오류로 수정 전과 같음). 새 테스트 3개(로컬 HTTP 서버로 모델 이름 선택, HTTP 오류 이유 표시, 서버 중단)는 수정 전 코드에서 2개가 실패하는 것을 확인했습니다.

**검증하지 못한 것**

- 모델 이름 수정 뒤 실제 녹음의 요약·번역 전체 실행. 보류된 요약 3건은 다음 수동 실행에서 처리됩니다.
- 여러 모델을 올린 서버에서 첫 번째가 아닌 모델을 골라야 하는 경우(설정 키 없음).
- `translation_pending`은 Kanban 스크립트의 종료 코드에 반영되지 않아, 번역 실패가 카드에 드러나지 않을 수 있습니다.
