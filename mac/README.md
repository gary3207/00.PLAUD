# Hermes PLAUD → Obsidian (macOS)

> 🇺🇸 English: [README.en.md](README.en.md)

수동 실행으로 PLAUD의 Transcript, 모든 Summary, Highlights를 원문 보존형 Markdown으로 가져오는 Hermes standalone 플러그인의 **macOS 버전**입니다. Windows 버전은 [`../windows`](../windows/README.md)입니다. 자동 시간 예약·스케줄러·Hermes Core 수정은 없습니다. 선택적 Kanban 연결 플러그인은 사용자가 Ready로 이동한 카드만 실행합니다.

가져오는 내용·번역 규칙·파일명·`YYYY/MM/` 폴더·`[원문참조]`·표지 이미지 처리 등 **동작은 Windows 버전과 같습니다.** 자세한 설명은 [Windows README의 「동작」](../windows/README.md#동작) 이하를 참고하세요. 이 문서는 macOS에서 다른 부분만 적습니다. Mac에는 PLAUD 오디오를 로컬 모델로 전사·요약하는 [로컬 처리](#로컬-처리-로컬-모델로-전사요약-mac-전용-선택) 경로가 추가로 있습니다.

## Windows 버전과 달라진 점

| 영역 | Windows | macOS |
|---|---|---|
| 이미지 인증 토큰 보관 | 현재 사용자 DPAPI | 로그인 Keychain에 32바이트 AES 키 보관 + AES-256-GCM 암호화(`credentials.bin`) |
| Aside CLI 경로 | `%LOCALAPPDATA%\Aside\CLI\current\aside.exe` | `~/.local/bin/aside` (공식 설치 스크립트가 만드는 링크) |
| Kanban 프로세스 격리 | Windows Job Object | Hermes Core `spawn_server(owned=True)`의 프로세스 그룹 + 취소 시 `killpg` |
| 컨트롤러 분리 실행 | `CREATE_NO_WINDOW` | 새 세션(`start_new_session`) |
| Node/npm 탐색 | PATH의 `node.exe` 옆 `node_modules/npm` | PATH의 `node`, 없으면 `~/.hermes/tools/node-*/bin/node`; npm은 `lib/node_modules/npm` |
| 상태 경로 검사 | 원본 경로 | 심볼릭 링크를 해석(`resolve()`)한 경로로 검사 (`/var`, `~/OneDrive` 같은 링크 허용) |
| 종료된 자식 프로세스 | 해당 없음 | zombie(미회수 종료 프로세스)를 살아 있는 것으로 보지 않음 |

Kanban 스킬(`hermes-plaud-kanban:plaud-kanban-manual-jobs`)은 `platforms: [macos]`로 선언되어 macOS에서 로드됩니다.

## 준비

- Hermes Agent(번들 Python·Node·npm 포함), 기존 Obsidian vault와 vault 아래 출력 폴더 이름.
- PLAUD 로그인과 Hermes 모델 인증은 별도입니다. 비밀번호·인증코드·토큰을 채팅에 제공하지 마세요.
- **Aside 브라우저와 Aside CLI** (Summary 표지 인증에만 필요, 최초·재인증 때). 텍스트 수집·번역은 Aside 없이 동작합니다.

```text
# Aside 앱 설치·로그인 후, CLI 설치 (공식 문서: https://docs.aside.com/help/developers.md)
curl -fsSL https://releases.aside.com/install.sh | bash
~/.local/bin/aside --version
~/.local/bin/aside account list          # signed in 인지 확인
~/.local/bin/aside host profiles --host local
```

설치 스크립트는 `~/.aside/cli`와 `~/.local/bin/aside`만 만들며 sudo·셸 설정 수정이 없습니다. 이미 있으면 갱신합니다.

## GitHub에서 설치

```text
hermes plugins install gary3207/00.PLAUD/mac/source --no-enable --yes-deps
```

설치 후 **Hermes 의존성을 import할 수 있는 Python**으로 runtime을 준비합니다. macOS의 시스템 `python3`은 안 됩니다. Hermes 환경의 venv Python은 해시 폴더 아래에 있으므로 아래처럼 찾습니다(여러 개면 현재 Hermes가 쓰는 것을 사용).

```text
HPY=$(ls -d ~/.hermes/installs/*/environments/*/venv/bin/python | head -1)
HERMES_HOME=~/.hermes PYTHONPATH=~/.hermes/hermes-agent \
  "$HPY" -B ~/.hermes/plugins/hermes-plaud/install_local.py --runtime-only \
  --vault "<vault 절대 경로>" --output "<vault 아래 출력 폴더>"
hermes plugins enable hermes-plaud --no-allow-tool-override
hermes plaud status
hermes plaud login
hermes plaud sync
```

`HERMES_HOME`은 사용할 Profile의 실제 홈이어야 합니다(기본 Profile은 `~/.hermes`). `--runtime-only`는 이미 설치된 동일 코드의 runtime·설정만 준비하고 코드를 덮어쓰지 않습니다. 모델 설정은 Hermes 것을 쓰므로 별도 API 키가 없습니다.

npm에서 `UNABLE_TO_VERIFY_LEAF_SIGNATURE`가 나면 인증서 신뢰 문제를 먼저 해결하세요. TLS 검증을 끄지 마세요.

### Summary 표지 인증 (선택)

```text
hermes plaud image-login   # 같은 PLAUD 계정으로 로그인된 외부 Aside 필요, 최초·재인증 때만
hermes plaud images        # 기존 Summary의 표지만 보완 (재번역 없음)
```

- 토큰은 Vault 밖 `plugin-data/hermes-plaud/web-auth/credentials.bin`에 암호화되어 저장되고, 암호화 키는 **로그인 Keychain**(`hermes-plaud` / `web-auth-key`)에 있습니다. 이 Mac의 사용자와 Keychain에 묶이므로 다른 기기로 옮기면 다시 `image-login` 해야 합니다.
- Keychain이 잠겨 있거나(예: SSH 원격 세션) 접근이 거부되면 **평문으로 저장하지 않고** `IMAGE_WEB_AUTH_INVALID`로 중단합니다. Mac의 일반(GUI) 로그인 세션에서 실행하세요. 처음에는 Keychain 접근 허용 창이 뜰 수 있습니다.
- 키 삭제(초기화): `security delete-generic-password -s hermes-plaud -a web-auth-key` 후 `image-login`을 다시 실행합니다.

## 가져올 폴더 선택 (My files)

PLAUD **My files의 폴더 중 가져올 폴더만** 고를 수 있습니다. 여러 개를 고를 수 있고 하위 폴더를 포함합니다. 설정하지 않으면 지금까지처럼 전부 가져옵니다.

```text
hermes plaud folders                            # 폴더 목록과 현재 선택 확인
hermes plaud folders --set Personal             # Personal 폴더(하위 포함)만
hermes plaud folders --set Personal Oracle      # 여러 폴더
hermes plaud folders --set "Personal/하위 폴더"   # 하위 폴더는 부모/자식 경로로
hermes plaud folders --clear                    # 다시 전체 가져오기
```

- 선택은 **이 Hermes Profile(컴퓨터)별**로 저장됩니다. 예: Mac은 `Personal`, 회사 PC는 `Oracle`. 설정 키는 `plugins.entries.hermes-plaud.settings.folders`이고 `/plaud folders …` 채팅 명령도 같습니다.
- 폴더 이름은 대소문자를 구분하지 않으며 공백이 있으면 따옴표로 묶습니다. 없는 이름이면 저장하지 않고 사용 가능한 폴더 목록을 알려 줍니다.
- 공식 MCP 목록에는 폴더 정보가 없어 PLAUD 웹 API로 폴더를 읽습니다. 따라서 `hermes plaud image-login`이 먼저 필요합니다. 녹음은 MCP 녹음 ID와 일치시켜 고릅니다.
- 폴더를 선택한 상태에서 인증 만료·폴더 없음·웹 API 응답 이상이 생기면 **전체를 가져오지 않고 중단**합니다. 오류 코드: `IMAGE_WEB_LOGIN_REQUIRED`(image-login 재실행), `FOLDER_NOT_FOUND`(이름 확인), `FOLDER_PAGINATION`·`FOLDER_SCHEMA`·`FOLDER_TREE_TOO_LARGE`(웹 API 구조 변경 가능성).
- 선택을 바꿔도 기존 노트는 삭제·이동하지 않습니다. 이후 실행에서 선택 밖 녹음을 처리하지 않을 뿐입니다. Kanban 수동 실행도 같은 선택을 따릅니다.
- 폴더를 선택하면 새 노트는 `<출력 폴더>/<선택한 폴더 경로>/YYYY/MM/`에 저장됩니다(하위 폴더 구조 유지, 부모와 자식을 함께 고르면 더 깊은 폴더 기준). 선택하지 않으면 `<출력 폴더>/YYYY/MM/`입니다. Windows 버전은 폴더를 선택해도 `YYYY/MM/`을 씁니다.
- `sync` 결과 JSON의 `folder_filter`에 선택한 폴더, 폴더 안 항목 수(`recordings_in_folders`), 실제 대상 수(`selected`), 폴더에는 있으나 MCP 목록에 없는 항목 수(`not_in_mcp_inventory`)가 나옵니다. 파일이 둘 이상 든 녹음의 추가 파일이 여기에 잡힐 수 있습니다.
- PLAUD 내부 웹 API(`/file-app/v4/folders/content`)에 의존하므로 서비스 구조가 바뀌면 유지보수가 필요합니다.

## Kanban 수동 실행 (선택)

[PLAUD Kanban 사용안내](PLAUD_Kanban_사용안내.md)를 참고하세요. 설치 경로는 `gary3207/00.PLAUD/mac/source/kanban`입니다.

## 로컬 처리: 로컬 모델로 전사·요약 (Mac 전용, 선택)

PLAUD의 Transcript·Summary를 가져오는 `sync`와 달리, 녹음 오디오를 받아 **이 Mac의 로컬 모델로 직접 전사·화자 분리·요약**하는 별도 경로입니다. 클라우드 모델을 호출하지 않습니다.

| 단계 | 사용하는 것 |
|---|---|
| 오디오 수집 | 공식 MCP `get_file`의 `presigned_url` (브라우저 불필요) |
| 전사 | Cohere Transcribe 2 (`transcribe-cli`, 단어 시각 포함) |
| 화자 분리 | Nemotron-3-Diarization |
| 요약·영어 발화 번역 | OpenAI 호환 로컬 LLM 서버 (기본 `http://127.0.0.1:8081/v1/chat/completions`, Qwen4) |

**준비**

- `ffmpeg`, `transcribe-cli`와 두 모델 파일, 그리고 OpenAI 호환 LLM 서버가 필요합니다. 기본 경로는 `~/Hermes/Projects/00.Agent/00.Hermes/source/local-ai` 아래이며, 설정 `plugins.entries.hermes-plaud.settings.local` 아래 같은 이름의 키(`transcribe_cli`, `stt_model`, `diar_model`, `ffmpeg`, `llm_url`, `output`)로 바꿀 수 있습니다.
- 전사는 LMC의 상주 STT 서버(`127.0.0.1:8090`, `scripts/stt_client.py`)를 먼저 쓰고, 서버가 꺼져 있으면 LMC `stt` 프로필로 `transcribe-cli`를 한 번 실행합니다. 화자 분리는 LMC `nemotron-diar` 프로필로 실행합니다(LMC: `~/Hermes/Projects/00.Agent/00.Local_Model_Control/source`). 가드가 거부하면 `LOCAL_STT_GUARD_REFUSED`로 중단하며, 가드를 우회하지 않습니다.
- PLAUD 최상위 폴더마다 저장할 vault를 지정합니다. 지정하지 않은 폴더의 녹음은 건너뛰고 `unmapped`로 셉니다.

```text
hermes plaud local-config --set Personal="/절대/경로/Personal vault" Oracle="/절대/경로/Oracle vault"
hermes plaud local-config                       # 현재 지정 확인
```

**실행**

```text
hermes plaud local-sync            # 새 녹음: 전사·화자 분리·요약 → Transcript·Summary 노트
hermes plaud local-audio           # 오디오 저장과 ▶ 재생 링크 (local-sync는 오디오를 붙이지 않음)
hermes plaud speakers              # Obsidian에서 고친 화자 이름을 지금 반영
```

- 저장 위치: `<vault>/Meeting Minutes/YYYY/MM/<시각> - <제목> - Transcript.md|Summary.md`. 오디오는 `<vault>/Meeting Minutes/_audio/YYYY/MM/<녹음 ID>.mp3`(32 kbps 모노, 분당 약 0.24 MB)입니다.
- **증분 처리:** 두 노트가 모두 있으면 건너뜁니다. 다시 처리하려면 두 노트를 지우고 실행합니다. 목록에 길이 정보가 없어 PLAUD에서 편집한 오디오는 감지하지 못합니다.
- **요약 실패:** Transcript는 남기고 다음 실행에서 요약만 다시 시도합니다(`summary_pending`).
- **화자 이름:** Transcript frontmatter의 `speaker_S1` 같은 속성을 고치면 Transcript·Summary 전체에 반영되고, 줄의 이름만 고치면 그 줄만 바뀝니다. 반영은 `local-sync`·`local-audio`·`speakers` 실행 때 이루어집니다. 같은 사람이 여러 화자로 나뉘었으면 같은 이름을 넣으세요. 특정 노트만 바꾸려면 `hermes plaud speakers --set "<Transcript 경로>" S1=이름`을 씁니다.
- **영어 발화:** 영어 발화 아래에 `> **[한글 번역]** …` 줄을 넣습니다. 이미 번역된 발화는 건너뛰므로 기존 노트도 다음 실행에서 채워집니다. 실패는 `translation_pending`에 남고 요약을 막지 않습니다.
- **▶ 재생 링크:** 각 발화 제목과 Summary의 `## 확인 필요` 시각에 붙습니다. Obsidian 기본 기능은 구간 재생(`#t=시작,끝`)을 지원하지 않으므로 **Media Extended** 커뮤니티 플러그인이 필요합니다. `확인 필요`의 시각은 LLM이 쓴 값이라 어긋날 수 있습니다.
- 로컬 처리 노트가 있는 vault에서는 기존 `sync`를 실행하지 마세요. `sync`가 이 노트를 자기 것으로 보고 다시 쓸 수 있습니다.

**LLM 서버와 오류 코드**

요청마다 서버의 `/v1/models` 목록에서 **첫 번째 모델 ID**를 골라 보냅니다. 서버의 모델 이름이 바뀌어도 설정을 고칠 필요가 없습니다. 여러 모델을 올린 서버라면 첫 번째 모델이 쓰입니다.

| 코드 | 뜻 |
|---|---|
| `LOCAL_LLM_HTTP_<상태 코드>: <서버 메시지>` | 서버가 요청을 거부함. 예: `LOCAL_LLM_HTTP_404: … model … not found` |
| `LOCAL_LLM_UNAVAILABLE` | 서버에 연결되지 않거나 응답을 읽을 수 없음 |
| `LOCAL_LLM_EMPTY` | 서버가 빈 답을 돌려줌 |

**Kanban에서 실행 (선택)**

`mac/scripts/plaud-hourly.sh`는 `local-sync`와 `local-audio`를 차례로 실행하고, 결과 JSON에 실패나 `summary_pending`이 있으면 종료 코드 1로 끝냅니다(`hermes plaud`는 실패해도 종료 코드 0이기 때문입니다). 같은 폴더의 `plaud-hourly-stages.json`은 Kanban 진행 단계 정의입니다. 이 스크립트는 이 저장소에 없는 별도 플러그인 **Kanban Job Manager**(`hermes kanban-jobs register --stages-json`)로 등록해 씁니다. Hermes cron은 `~/.hermes/scripts/` 안의 스크립트만 실행하므로 그 위치에 링크를 둡니다. 현재 운영은 시간 예약을 일시정지하고, 대기 카드를 Ready로 옮길 때만 실행합니다. `translation_pending`은 종료 코드에 반영하지 않습니다.

## 개발·검증

외부 계정·모델 호출 없이 합성 자료와 임시 home/board로 검증합니다. 이 폴더(`mac/`)에서 Hermes venv Python으로 실행합니다.

```text
HPY=$(ls -d ~/.hermes/installs/*/environments/*/venv/bin/python | head -1)
PYTHONPATH=source:$HOME/.hermes/hermes-agent "$HPY" -B -m unittest discover -s source/tests -v
PYTHONPATH=source/kanban:source:$HOME/.hermes/hermes-agent "$HPY" -B -m unittest discover -s source/kanban -p "test_*.py" -v
# 임시 Hermes home에서 설치·활성화·CLI 인식·MCP handshake (로그인 없음)
PYTHONPATH=$HOME/.hermes/hermes-agent "$HPY" -B source/verify_install.py
```

검증 결과와 한계는 [VERIFICATION.md](VERIFICATION.md)에 있습니다. `verify_live.py`·`retry_failed.py`·`rename_notes.py`는 Windows 버전과 같은 운영 도우미이며 Mac에서 실제 계정으로 실행해 보지 않았습니다.

## 라이선스

MIT. 루트의 [LICENSE](../LICENSE)를 참고하세요.
