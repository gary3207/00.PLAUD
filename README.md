# Hermes PLAUD → Obsidian

> 🇺🇸 English: [README.en.md](README.en.md)

PLAUD 녹음기의 회의 기록을 Obsidian vault에 Markdown 노트로 가져오는 Hermes Agent 플러그인입니다. 모든 작업은 사용자가 직접 실행할 때만 돌아가며, 플러그인 자체에는 자동 시간 예약이 없습니다.

- **원문 Import (`sync`)**: PLAUD가 만든 Transcript·Summary·Highlights를 원문 그대로 보존하고, 한국어가 아닌 부분에 한국어 번역을 덧붙입니다. Windows·macOS 공통입니다.
- **로컬 처리 (`local-sync`)**: 녹음 오디오를 받아 이 컴퓨터의 로컬 모델로 직접 전사·화자 분리·요약합니다. macOS 전용입니다.
- **Kanban 수동 실행**: Hermes Kanban 보드에서 대기 카드를 Ready로 옮기면 Import가 실행되고, 진행 단계와 결과가 카드에 남습니다.

플랫폼별 폴더(`windows/`, `mac/`)는 각각 단독으로 설치할 수 있도록 코드를 공유하지 않고 따로 유지합니다.

## 주요 기능

| 기능 | 내용 | Windows | macOS |
|---|---|:-:|:-:|
| 원문 Import | Transcript(화자·시각·발언 단락 유지), 모든 Summary, Highlights를 원문 보존형 Markdown으로 저장. 재요약하지 않음 | ✅ | ✅ |
| 한국어 번역 | 한국어가 아닌 발언·Summary 뒤에 Hermes에 설정된 모델로 번역을 덧붙임. 검사에 걸린 단위는 `[원문참조]` 표시 후 원문 보존 | ✅ | ✅ |
| 증분 처리 | 매번 전체 목록을 조회하되 신규·변경·누락 파일만 처리. 원문이 같으면 번역·렌더 캐시 재사용 | ✅ | ✅ |
| 폴더 선택 | PLAUD My files 중 가져올 폴더만 지정(여러 개, 하위 폴더 포함) — `hermes plaud folders` | ✅ | ✅ |
| Summary 표지 이미지 | Summary 카드 원본 이미지를 vault에 저장해 로컬 임베드 — `image-login`, `images` | ✅ | ✅ |
| 파일명·폴더 정리 | `YYYY-MM-DD HH-MM-SS - 제목 - 종류.md`, 녹음 날짜별 `YYYY/MM/` 폴더. 기존 노트 일괄 정리 도구 `rename_notes.py` | ✅ | ✅ |
| Kanban 수동 실행 | 별도 플러그인 `hermes-plaud-kanban`. Ready로 옮긴 카드만 실행, 취소·실패·인증 대기를 카드에 표시 | ✅ | ✅ |
| 로컬 처리 | 오디오 → Cohere Transcribe 2 전사 → Nemotron 화자 분리 → 로컬 LLM(Qwen4) 요약. 화자 이름 일괄 변경, 영어 발화 한국어 번역, 발언별 ▶ 재생 링크 | — | ✅ |

## 두 처리 방식 비교

| 항목 | 원문 Import (`sync`) | 로컬 처리 (`local-sync`, macOS) |
|---|---|---|
| 입력 | PLAUD가 만든 Transcript·Summary·Highlights 텍스트 (공식 MCP `@plaud-ai/mcp@0.3.14`) | 녹음 오디오 파일 (공식 MCP `get_file`의 다운로드 URL) |
| 전사·화자 | PLAUD 결과 그대로 | Cohere Transcribe 2 + Nemotron-3-Diarization (로컬) |
| 요약 | PLAUD Summary 그대로 (재요약 없음) | OpenAI 호환 로컬 LLM 서버가 새로 작성 |
| 번역 | 한국어가 아닌 모든 부분, Hermes 설정 모델 | 영어 발화만, 로컬 LLM |
| 외부 모델 호출 | Hermes 설정에 따름 | 없음 |
| 노트 | `<출력 폴더>/YYYY/MM/… - Transcript/Summary/Highlights.md` | `<vault>/Meeting Minutes/YYYY/MM/… - Transcript/Summary.md` + `_audio/` |
| 저장 vault | 설정한 vault 하나 | PLAUD 최상위 폴더별로 지정한 vault |

두 방식의 노트를 같은 vault의 같은 폴더에 섞지 마세요. `sync`가 로컬 처리 노트를 자기 노트로 보고 다시 쓸 수 있습니다.

## 처리 흐름

**원문 Import (`sync`)**

1. 준비: 출력 경로 검사와 실행 잠금, 기존 노트 인덱스 작성
2. 목록 조회: PLAUD 전체 목록을 받아 ID·중복 검사(폴더를 선택했으면 해당 폴더의 녹음만)
3. 기록별 처리: 원문 조회 → 변경·미완료·무결성 비교 → 변경이 없으면 생략, 있으면 캐시 또는 번역 → 텍스트 렌더링 → Summary 표지 조회·저장 → 안전 검사 후 원자적 저장·파일명 갱신
4. 마무리: 다시 인덱스를 만들어 산출물 검증, 결과 JSON과 `last-report.json` 기록

**로컬 처리 (`local-sync` → `local-audio`)**

1. Obsidian에서 고친 화자 이름을 기존 노트에 반영
2. 새 녹음의 오디오 다운로드 → 16 kHz 변환
3. 전사와 화자 분리(공용 메모리 가드 LMC를 거쳐 실행) → Transcript 노트 저장
4. 로컬 LLM으로 요약 → Summary 노트 저장(실패하면 Transcript만 두고 다음 실행에서 요약만 재시도)
5. 영어 발화 아래 한국어 번역 추가
6. `local-audio`: 압축 오디오를 vault에 저장하고 발언 제목과 Summary `## 확인 필요` 시각에 ▶ 재생 링크 추가

## 저장소 구조

```text
README.md / README.en.md        이 문서
LICENSE                         MIT
windows/                        Windows 버전
├─ README.md                    설치·동작·운영 가이드
├─ PLAUD_Kanban_사용안내.md      Kanban 수동 실행 가이드
├─ VERIFICATION.md              검증 기록 (영문 원문, 한국어판 VERIFICATION.ko.md)
└─ source/                      Import 엔진 플러그인 hermes-plaud
   ├─ plugin.yaml, __init__.py  플러그인 정의와 hermes plaud 명령
   ├─ plaud_obsidian/           엔진 모듈 (아래 표)
   ├─ install_local.py          runtime 준비·설정
   ├─ verify_install.py         임시 Hermes home에서 설치·handshake 검증
   ├─ verify_live.py            실제 계정 반복 실행 시험(모델 호출 차단)
   ├─ retry_failed.py           보고서의 실패 기록만 재처리
   ├─ rename_notes.py           기존 노트 파일명·YYYY/MM 폴더 정리
   ├─ build_package.py          배포 ZIP 생성
   ├─ tests/                    오프라인 테스트
   └─ kanban/                   Kanban 연결 플러그인 hermes-plaud-kanban (+ 운영 Skill, 테스트)
mac/                            macOS 버전 (구성은 windows/와 같음)
├─ README.md, PLAUD_Kanban_사용안내.md, VERIFICATION.md (+ .en.md 영문판)
├─ source/                      위와 같은 구성 + 로컬 처리 모듈
└─ scripts/                     plaud-hourly.sh, plaud-hourly-stages.json (로컬 처리 Kanban 실행용)
```

| 모듈 (`source/plaud_obsidian/`) | 역할 |
|---|---|
| `provider.py`, `mcp_transport.py` | 공식 PLAUD MCP 연결, 목록·원문 조회 |
| `engine.py` | 노트 인덱스, 경로·파일명 결정, 원자적 저장, 소유권 검사 |
| `documents.py` | Transcript·Summary·Highlights Markdown 렌더링 |
| `translation.py` | Hermes 모델을 통한 한국어 번역(12,000자 단위 분할, 캐시) |
| `folders.py` | My files 폴더 트리 조회와 선택 |
| `media.py`, `web_media.py`, `workspace_api.py`, `workspace_login.py` | Summary 표지 이미지와 웹 API 인증 |
| `aside_login.py` | Aside 브라우저를 통한 PLAUD 로그인 |
| `local_pipeline.py`, `local_stt.py`, `speakers.py` | 로컬 처리 파이프라인, 전사·화자 분리 실행, 화자 이름·번역·재생 링크 (macOS만) |

## 시작하기

자세한 준비물과 명령은 플랫폼별 README에 있습니다. 전체 순서는 같습니다.

1. **준비**: Hermes Agent(번들 Python·Node·npm 포함), 기존 Obsidian vault와 vault 아래 출력 폴더 이름. Summary 표지나 폴더 선택을 쓰려면 Aside 브라우저와 CLI도 필요합니다.
2. **설치**: `hermes plugins install gary3207/00.PLAUD/<windows|mac>/source --no-enable --yes-deps`
3. **runtime 준비**: Hermes 의존성을 import할 수 있는 Python으로 `install_local.py --runtime-only --vault "<vault 절대 경로>" --output "<출력 폴더>"` 실행
4. **활성화·로그인**: `hermes plugins enable hermes-plaud --no-allow-tool-override` → `hermes plaud status` → `hermes plaud login`
5. **실행**: `hermes plaud sync`, 결과 JSON의 `failed`·`pending` 확인
6. **선택 기능**: 폴더 선택(`folders`), 표지(`image-login` → `images`), Kanban 연결(`.../source/kanban` 별도 설치), macOS 로컬 처리(`local-config` → `local-sync` → `local-audio`)

정확한 버전으로 재구성하려면 설치 명령에 검증된 40자리 commit SHA를 `--ref`로 지정합니다. 엔진과 Kanban 연결 플러그인은 같은 commit으로 설치하세요.

## 명령 요약

| 명령 | 하는 일 | 플랫폼 |
|---|---|---|
| `hermes plaud configure --vault <경로> --output <폴더>` | vault와 출력 폴더 설정 | 공통 |
| `hermes plaud status` | 설정과 runtime 설치 상태 확인 | 공통 |
| `hermes plaud login [--aside]` | PLAUD 로그인 (`--aside`: Aside 브라우저로 승인) | 공통 |
| `hermes plaud sync` | 원문 Import 실행 | 공통 |
| `hermes plaud folders [--set …] [--clear]` | 가져올 폴더 확인·지정·해제 (먼저 `image-login` 필요) | 공통 |
| `hermes plaud image-login` | Summary 표지·폴더용 웹 인증 (최초·재인증 때만) | 공통 |
| `hermes plaud images` | 기존 Summary의 표지만 보완 (재번역 없음) | 공통 |
| `hermes plaud local-config [--set 폴더=vault …]` | 로컬 처리의 폴더별 저장 vault 지정 | macOS |
| `hermes plaud local-sync [--limit N]` | 로컬 전사·화자 분리·요약 | macOS |
| `hermes plaud local-audio [--record ID …]` | 오디오 저장과 ▶ 재생 링크 | macOS |
| `hermes plaud speakers [--set 노트 S1=이름 …]` | 고친 화자 이름 반영 | macOS |
| `hermes plaud-kanban initialize\|status --board <보드>` | Kanban 대기 카드 생성·상태 확인 | 공통 (연결 플러그인) |

새 Hermes 세션에서는 `/plaud status`처럼 채팅 명령으로도 쓸 수 있습니다. `hermes plaud`는 실패해도 종료 코드 0으로 끝나므로, **성공 여부는 결과 JSON의 `success`·`failed`·`pending`으로 판단**하세요.

## Vault에 생기는 결과

```text
<vault>/<출력 폴더>/
├─ 2026/10/2026-10-23 09-00-00 - 회의 제목 - Transcript.md
├─ 2026/10/2026-10-23 09-00-00 - 회의 제목 - Summary.md
├─ 2026/10/2026-10-23 09-00-00 - 회의 제목 - Highlights.md
├─ 날짜 미상/                          녹음 날짜를 알 수 없는 노트
└─ _attachments/2026/10/<녹음 ID>/     Summary 표지 원본
```

- 내부 ID는 파일명이 아니라 frontmatter에 둡니다. 이름이 겹칠 때만 8자리 구분자를 붙입니다.
- macOS에서 폴더를 선택하면 새 노트가 `<출력 폴더>/<선택한 폴더 경로>/YYYY/MM/`에 저장됩니다. Windows는 폴더를 선택해도 `YYYY/MM/`을 씁니다.
- 기존 노트는 발견한 위치에서 갱신하며 자동으로 옮기거나 지우지 않습니다. PLAUD에서 삭제한 녹음의 노트도 지우지 않습니다.
- 로컬 처리 노트는 `<vault>/Meeting Minutes/YYYY/MM/`, 오디오는 `<vault>/Meeting Minutes/_audio/YYYY/MM/<녹음 ID>.mp3`에 저장합니다.

## 데이터와 보안

- 원문·번역 캐시, runtime, 인증 정보, 실행 보고서(`last-report.json`), 백업은 vault 밖 `${HERMES_HOME}/plugin-data/hermes-plaud/`에 둡니다. Kanban 실행 기록은 `plugin-data/hermes-plaud-kanban/`에 있습니다.
- 표지·폴더용 웹 인증 토큰은 암호화해 저장합니다. Windows는 현재 사용자 DPAPI, macOS는 로그인 Keychain의 키로 AES-256-GCM을 씁니다. Keychain이 잠겨 있으면 평문으로 저장하지 않고 중단합니다.
- PLAUD 로그인과 Hermes 모델 인증은 별개입니다. 비밀번호·인증코드·토큰을 채팅에 보내지 마세요.
- 개인 회의 자료, 인증 정보, 실행 기록, vault 내용은 이 저장소와 배포 ZIP에 포함하지 않습니다.
- 표지와 폴더 기능은 공개 API가 아닌 PLAUD 내부 웹 API에 의존하므로, 서비스 구조가 바뀌면 유지보수가 필요할 수 있습니다.

## 플랫폼별 상태

| 플랫폼 | 엔진 / Kanban 연결 | 상태 |
|---|---|---|
| Windows | `hermes-plaud` 1.1.0 / `hermes-plaud-kanban` 1.0.0 | v1.0.1까지 운영 검증. 1.1.0의 폴더 선택 기능은 Windows에서 실행해 보지 않음 ([검증 기록](windows/VERIFICATION.ko.md)) |
| macOS | `hermes-plaud` 1.2.0-macos / `hermes-plaud-kanban` 1.1.0-macos | 오프라인·격리 설치 검증. 원문 Import는 실계정 미검증, 로컬 처리는 실계정으로 운영 중 ([검증 기록](mac/VERIFICATION.md)) |

## 문서 안내

| 문서 | 한국어 | English |
|---|---|---|
| Windows 설치·동작·운영 | [windows/README.md](windows/README.md) | [windows/README.en.md](windows/README.en.md) |
| Windows Kanban 수동 실행 | [windows/PLAUD_Kanban_사용안내.md](windows/PLAUD_Kanban_사용안내.md) | [windows/PLAUD_Kanban_사용안내.en.md](windows/PLAUD_Kanban_사용안내.en.md) |
| Windows 검증 기록 | [windows/VERIFICATION.ko.md](windows/VERIFICATION.ko.md) | [windows/VERIFICATION.md](windows/VERIFICATION.md) |
| macOS 설치·차이점·로컬 처리 | [mac/README.md](mac/README.md) | [mac/README.en.md](mac/README.en.md) |
| macOS Kanban 수동 실행 | [mac/PLAUD_Kanban_사용안내.md](mac/PLAUD_Kanban_사용안내.md) | [mac/PLAUD_Kanban_사용안내.en.md](mac/PLAUD_Kanban_사용안내.en.md) |
| macOS 검증 기록 | [mac/VERIFICATION.md](mac/VERIFICATION.md) | [mac/VERIFICATION.en.md](mac/VERIFICATION.en.md) |

macOS README는 Windows와 다른 부분만 적고, 공통 동작(번역 규칙, 파일명, 표지 처리 등)은 Windows README를 참조합니다.

## 구조 변경 안내

이전에는 Windows 코드가 저장소 루트의 `source/`에 있었습니다. 지금은 `windows/source/`입니다. 이전 `.../00.PLAUD/source`로 설치하던 명령은 새 경로로 바꿔야 하며, 이전 commit SHA를 `--ref`로 고정한 설치는 그대로 동작합니다.

## 라이선스

MIT ([LICENSE](LICENSE)). 공식 PLAUD npm 패키지와 Hermes, 각 서비스의 이용 조건·라이선스는 따로 적용됩니다.
