# Hermes PLAUD → Obsidian (Windows)

> 🇺🇸 English: [README.en.md](README.en.md)

> 이 폴더는 **Windows** 전용입니다. macOS는 [`../mac`](../mac/README.md)을 사용하세요. 아래 `source/...` 상대 경로와 명령은 이 `windows/` 폴더를 기준으로 합니다. 저장소 구조 변경(이전 `source/` → `windows/source/`)으로 GitHub 설치 경로가 바뀌었습니다.

수동 실행으로 PLAUD의 Transcript, 모든 Summary, Highlights를 원문 보존형 Markdown으로 가져오는 Hermes standalone 플러그인입니다. 자동 시간 예약·스케줄러·Hermes Core 수정은 없습니다. 선택적 Kanban 연결 플러그인은 사용자가 Ready로 이동한 카드만 실행합니다.

## 현재 구조: Import 엔진 + 선택적 Kanban 연결

- `source/`: `hermes-plaud` Import 엔진 v1.0.1 기반 소스. 인증 진단·`f_` ID 호환·번역 연결 복구와 미완료 원문 보존을 포함하며 정상 번역 캐시·파일명 정책은 유지합니다.
- `source/kanban/`: 별도 `hermes-plaud-kanban` 연결 플러그인 v1.0.0. 같은 Profile의 엔진을 재사용하며 Scheduled 수동 대기 → Ready 시작 → Running → Done/Blocked 흐름을 관리합니다.
- 두 플러그인은 별도 설치합니다. 기존 엔진만 설치하는 명령은 변경하지 않습니다.
- Kanban 설치·재구성·취소·검증 방법은 [PLAUD Kanban 사용안내](PLAUD_Kanban_사용안내.md)에 있습니다. 개인 카드·실행 이력·인증은 저장소에서 복원하지 않습니다.
- 기존 v1.0.1 Release ZIP은 엔진 전용 배포입니다. Kanban 연결까지 재구성하려면 두 설치 경로가 포함된 현재 저장소 commit을 사용하세요. 이전 Release/tag는 변경하지 않습니다.
- 연결 플러그인에는 현재 운영 스킬 `plaud-kanban-manual-jobs`도 포함됩니다. 활성화한 새 Hermes 세션에서 `hermes-plaud-kanban:plaud-kanban-manual-jobs`로 조회하며, 별도 로컬 스킬 복사나 개인 프로젝트 경로가 필요하지 않습니다.

## 동작

- 최초에는 조회 가능한 전체 자료를 가져옵니다. 이후에는 전체 목록을 조회하되 신규·변경·파일 누락만 처리합니다.
- Transcript: 원본 화자·시각·발언 단락과 줄바꿈을 유지하고, 비한국어 발언 뒤에 한국어 번역을 붙입니다.
- Summary/Highlights: 원문 뒤에 전체 한국어 번역을 붙입니다. 재요약하지 않습니다.
- 번역이 검사에 걸리면 해당 번역 단위에 `[원문참조]`를 표시하고 원문은 그대로 보존합니다. 번역이 없으면 표시만 제공합니다. 자동 교정 재번역은 하지 않습니다.
- 한국어 원문은 번역을 생략합니다. 영문 제품명 등이 포함된 혼합 문장은 보수적으로 번역할 수 있습니다.
- 플러그인 소유권이 확인된 결과만 원자적으로 덮어씁니다. 관련 없는 노트는 보호하고, PLAUD에서 삭제된 자료의 노트를 자동 삭제하지 않습니다.
- 원문이 같으면 정상 번역·렌더 캐시를 재사용합니다. 모델 변경만으로 재번역하지 않습니다.
- 파일명은 `YYYY-MM-DD HH-MM-SS - 미팅 제목 - Transcript/Summary/Highlights.md`입니다. 내부 ID는 파일명이 아니라 frontmatter에 유지합니다. 같은 이름이 충돌할 때만 짧은 8자리 구분자를 붙입니다.
- 신규 노트는 출력 폴더 아래 녹음 날짜의 `YYYY/MM/`에 저장합니다. 예: `Meeting Minutes/2026/10/`. 날짜를 알 수 없으면 `날짜 미상/`에 저장합니다. 기존 노트는 자동 이동하지 않고 발견한 위치에서 갱신합니다.
- 시각은 원본에 저장된 날짜·시각을 유지하며, 시간대를 추측하여 변환하지 않습니다. 숫자 epoch는 UTC로 해석합니다. 긴 제목은 파일명 길이 제한에 맞게 줄이되 본문·원래 제목은 그대로 유지합니다.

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
- `sync` 결과 JSON의 `folder_filter`에 선택한 폴더, 폴더 안 항목 수(`recordings_in_folders`), 실제 대상 수(`selected`), 폴더에는 있으나 MCP 목록에 없는 항목 수(`not_in_mcp_inventory`)가 나옵니다. 파일이 둘 이상 든 녹음의 추가 파일이 여기에 잡힐 수 있습니다.
- PLAUD 내부 웹 API(`/file-app/v4/folders/content`)에 의존하므로 서비스 구조가 바뀌면 유지보수가 필요합니다.

## Summary 표지 이미지와 Vault 첨부 폴더

Summary의 `plaud://image?type=summaryCard` 참조는 원문에 보존하고, 표지 원본 파일을 출력 폴더의 `_attachments/YYYY/MM/녹음-ID/카드-ID.확장자`에 저장해 로컬 임베드합니다. 원문과 한국어 번역에 같은 참조가 있어도 이미지 파일과 표시 블록은 하나만 사용합니다. PNG/JPEG/WebP 원본 바이트를 보존하며 최대 20 MiB, MIME·파일 서명·경로·소유권을 검사합니다. 알 수 없는 날짜는 `날짜 미상/`을 사용합니다.

텍스트는 기존 공식 MCP, 표지는 별도 **Web workspace API 인증**을 사용합니다. 최초·재인증 때만 사용자의 외부 Aside에서 정상 Web 인증으로 새 workspace access/refresh 토큰을 발급받습니다. 기존 쿠키/localStorage/저장 토큰을 추출하지 않습니다. 새 인증 응답은 브라우저 페이지 안에서 일회용 키로 봉인한 뒤 전달하고, Windows 현재 사용자 DPAPI로 암호화하여 Vault 밖 `plugin-data/hermes-plaud/web-auth/credentials.bin`에 보관합니다. 토큰·서명 URL을 노트/로그/Git에 기록하지 않습니다.

평상시 수집과 토큰 갱신은 Python HTTPS API로 수행하며 Aside·DOM·화면 캡처·브라우저 프로세스를 호출하지 않습니다. API Bearer는 검증한 workspace API origin에만 보내고, 이미지 저장소 요청에는 전달하지 않습니다. 초기 인증에는 기존 외부 Aside/CLI 및 Hermes에 포함된 cryptography가 필요하지만 브라우저 패키지나 새 Python 의존성을 설치하지 않습니다. 암호화 저장은 현재 Windows 사용자에 묶이며 다른 기기·사용자로 옮기면 다시 image-login을 해야 합니다.

기존 단일 표지 Import 범위를 유지하며, 파일 상세의 정확한 `meta.file_id`와 `relation_content_mapping[표지 ID]`로 원본을 연결합니다. 구형 `oc_su_..._iN`도 같은 API를 사용하며 파일명·순서·접두어 변환으로 추측하지 않습니다. 표지가 여러 개이거나 참조 목록이 불완전하면 이미지 실패로 보고하고 정상 텍스트를 보존합니다.

```text
hermes plaud image-login
hermes plaud images
```

첫 명령은 공식 MCP current-user와 같은 계정/workspace인지 확인하고, 외부 Aside의 정상 Web 인증으로 API 토큰을 발급·암호화 저장합니다. 로그인하지 않았다면 Aside를 열고 authenticated:false를 반환하므로 사용자가 로그인한 뒤 image-login을 다시 실행합니다. 창을 연 것만으로 성공을 표시하지 않습니다. 두 번째 명령은 브라우저·MCP 원문 조회·모델 번역 없이 기존 소유 Summary의 이미지만 보완합니다. 변경 노트는 private `backups/media-*`, 결과는 `last-media-report.json`에 보관하며 기존 업무 Import의 `last-report.json`과 실행 History를 변경하지 않습니다.

Aside 프로필을 지정하려면 `aside host profiles --host local`로 확인한 ID를 `hermes config set plugins.entries.hermes-plaud.settings.aside_profile "<Aside profile ID>"`로 저장합니다. Aside 전역 기본 프로필이나 다른 계정 설정은 바꾸지 않습니다.

일반 `sync`와 Kanban Import에서도 Summary 표지를 처리합니다. 텍스트가 변경되지 않아도 이미지 상태는 확인하며, 같은 바이트의 이미지·노트는 다시 쓰지 않습니다. 현재는 표지 변경을 놓치지 않도록 수동 실행마다 이미지 원본을 조회하므로 네트워크 다운로드 자체를 생략한다고 보장하지 않습니다. 누락된 로컬 이미지는 재번역 없이 복구합니다. 이미지 실패 시 이미 저장된 원문·번역과 정상 노트는 보존하고 실패를 표시하며, 이미지 로그인이 필요하면 `IMAGE_WEB_LOGIN_REQUIRED`를 보고합니다.

이 기능은 Summary 표지를 대상으로 합니다. 녹음 중 사진 첨부·Ask Plaud의 별도 Infographic·SVG/GIF는 이번 지원 범위가 아닙니다. 공개 MCP 이미지 API가 아닌 내부 Web API이므로 서버 계약 변경 시 유지보수가 필요합니다. refresh 만료·철회·SSO 요구 시 image-login 재인증이 필요하며 최초 로그인 한 번으로 영구 무인 동작을 보장하지 않습니다. 인증이 없을 때 업무 실행이 자동으로 브라우저를 띄우는 fallback은 없습니다. 오프라인 테스트와 실제 계정·설치·이미지 검증은 별도로 구분합니다.

## 기존 암호형 파일명 변경 (v1.0.1)

정상 Import에서도 소유권을 확인한 기존 파일명을 자동 갱신합니다. 원문이 같으면 파일명만 바꾸고 재번역하지 않습니다. 계정·모델 호출 없이 기존 노트만 바꾸려면 설치본 또는 프로젝트의 `rename_notes.py`를 실행합니다.

```text
<Hermes-Python> -B source/rename_notes.py --home "<HERMES_HOME>" --vault "<vault 절대 경로>" --output "<출력 폴더>"
<Hermes-Python> -B source/rename_notes.py --home "<HERMES_HOME>" --vault "<vault 절대 경로>" --output "<출력 폴더>" --apply
```

기본값은 변경 계획만 확인합니다. `--apply`는 소유권·본문 hash·중복·경로를 검증하고, private `plugin-data/hermes-plaud/backups`에 원래 이름·내용의 ZIP을 만든 뒤 이름만 변경합니다. 원문·번역·mtime을 보존하며 관련 없는 노트는 변경하지 않습니다. 중복 소유권이나 본문 수정이 발견되면 중단합니다. private 백업과 `rename-report.json`을 GitHub에 올리지 마세요.

## 기존 노트를 연도·월 폴더로 한 번만 정리

실행 중인 PLAUD Job/Import가 없을 때 저장소 루트에서 실행합니다. `--folders`는 파일명을 바꾸지 않고 저장된 녹음 날짜의 `YYYY/MM/` 폴더로 이동합니다. 날짜를 알 수 없으면 `날짜 미상/`을 사용합니다.

```text
<Hermes-Python> -B source/rename_notes.py --home "<HERMES_HOME>" --vault "<vault 절대 경로>" --output "<출력 폴더>" --folders
<Hermes-Python> -B source/rename_notes.py --home "<HERMES_HOME>" --vault "<vault 절대 경로>" --output "<출력 폴더>" --folders --apply
```

첫 명령은 이동 계획만 확인합니다. `--apply`는 기존 private ZIP 백업·소유권·경로·충돌 검사를 그대로 사용하며 파일명·내용·수정 시각을 보존합니다. 다시 실행하면 이미 정리된 노트는 이동하지 않습니다. Import·재번역·자동 스케줄을 실행하지 않으며 관련 없는 노트는 변경하지 않습니다.

## 준비

- Hermes Agent, Hermes가 사용하는 Python 환경, Node.js와 npm이 필요합니다.
- 현재 Windows 환경에서 검증했습니다. Linux/macOS의 설치 경로·CLI 재구성은 미검증입니다.
- 기존 Obsidian vault와 vault 아래의 출력 폴더 이름을 준비합니다.
- PLAUD 로그인과 Hermes 모델 인증은 별도입니다. 비밀번호·인증코드·토큰을 채팅에 제공하지 마세요.
- 번역에 실제 모델 요청이 발생할 수 있습니다. 긴 기록의 최초 전체 번역은 오래 걸릴 수 있습니다.
- 텍스트 수집은 공식 npm `@plaud-ai/mcp@0.3.14`를 사용합니다. Summary 표지는 최초·재인증에만 외부 Aside를 사용하며, 평상시 원본 URL 조회·다운로드·토큰 갱신은 직접 HTTPS API로 처리합니다.

## GitHub에서 설치

현재 저장소는 공개이며 소스 조회에는 계정 인증이 필요하지 않습니다. GitHub 접근 정책에 따라 인증이 필요한 환경에서는 해당 계정의 credential helper를 사용하세요. PLAUD·모델 인증은 소스 다운로드와 별개입니다.

```text
hermes plugins install gary3207/00.PLAUD/windows/source --no-enable --yes-deps
```

정확한 버전으로 재구성하려면 검증된 40자리 commit SHA를 `--ref`에 지정합니다.

플러그인 설치 후, **Hermes 모듈을 import할 수 있는 Hermes 관리 Python**으로 다음을 실행합니다. 일반 시스템 Python과 혼동하지 마세요. `HERMES_HOME`은 사용할 Profile의 실제 홈이어야 합니다.

```text
<Hermes-Python> -B <HERMES_HOME>/plugins/hermes-plaud/install_local.py --runtime-only --vault "<vault 절대 경로>" --output "<vault 아래 출력 폴더>"
hermes plugins enable hermes-plaud --no-allow-tool-override
hermes plaud status
hermes plaud login
hermes plaud sync
```

`--runtime-only`는 이미 설치된 동일 코드의 runtime·설정만 준비합니다. 플러그인 코드를 덮어쓰지 않습니다. Hermes의 모델 설정을 이용하므로 이 플러그인에 별도 모델 API 키를 넣지 않습니다.

npm에서 `UNABLE_TO_VERIFY_LEAF_SIGNATURE`가 발생하면 해당 환경의 인증서 신뢰 문제를 먼저 해결하세요. TLS 검증을 끄지 마세요. 이미 필요한 패키지·의존성이 캐시에 있는 경우에만 명령 범위의 `npm_config_offline=true`로 같은 고정 버전을 준비할 수 있습니다. 이것은 새 PC의 온라인 다운로드 검증을 대신하지 않습니다.

## ZIP 또는 clone으로 설치

배포 ZIP을 풀거나 저장소를 clone한 폴더에서 실행합니다.

```text
<Hermes-Python> -B source/install_local.py --vault "<vault 절대 경로>" --output "<vault 아래 출력 폴더>"
hermes plugins enable hermes-plaud --no-allow-tool-override
hermes plaud status
hermes plaud login
hermes plaud sync
```

기존 플러그인 폴더가 있으면 일반 설치는 중단합니다. 임의 삭제하지 마세요. 동일 코드는 `--runtime-only`로 설정할 수 있지만, 버전 교체는 diff·상태·설치 출처를 확인한 뒤 처리해야 합니다.

## 수동 사용과 보고서

```text
hermes plaud status
hermes plaud sync
```

새 Hermes 세션에서는 `/plaud status`, `/plaud sync`도 사용할 수 있습니다. 긴 최초 Import는 CLI 실행을 권장합니다.

- CLI 마지막 JSON의 `failed`, `pending`을 확인합니다. **종료 코드만으로 전체 성공을 판단하지 마세요.**
- `pending`의 `Highlights: unavailable`은 해당 자료가 조회되지 않았다는 뜻이며 임의로 Highlight를 생성하지 않습니다.
- `${HERMES_HOME}/plugin-data/hermes-plaud/last-report.json`은 마지막 실행 범위의 보고서입니다. 부분 재처리의 총계를 전체 계정 총계로 오해하지 마세요.
- 원문·번역 캐시·인증과 runtime은 `${HERMES_HOME}/plugin-data/hermes-plaud`에 저장됩니다. Vault·GitHub·배포 ZIP에 포함하지 마세요.
- JSON 구조·발언 ID·원문 연결·파일 경계는 검증하지만, 의미상 번역 정확성을 보증하지 않습니다. `[원문참조]` 구간은 원문을 확인하세요.

## 개발·검증

구현·테스트·설치·검증 스크립트는 `source/` 아래에 있습니다. 두 테스트 suite 모두 Hermes 모듈과 해당 관리 Python의 의존성을 사용합니다. 외부 계정·모델 호출 없이 합성 자료와 임시 home/board로 검증합니다.

```text
PYTHONPATH=source python -B -m unittest discover -s source/tests -v
PYTHONPATH=source/kanban python -B -m unittest discover -s source/kanban -p "test_*.py" -v
```

`source/verify_install.py`는 별도의 임시 Hermes home/vault에서 실제 설치·활성화·명령 인식·runtime handshake를 검증하며 로그인은 하지 않습니다. GitHub 설치 시험에는 `--repo`와 정확한 `--revision`을 지정할 수 있습니다.

`source/verify_live.py`는 인증된 실제 계정을 읽되 모델 호출을 차단한 반복 실행 시험입니다. 새 기록이 생기거나 재번역이 필요하면 의도적으로 실패합니다. 누락 복구는 실제 노트를 삭제하지 않고 임시 private vault에서 재현합니다.

`source/retry_failed.py`는 명시한 기존 보고서의 실패 record만 수동으로 재처리하는 운영 도우미입니다. 보고서·개인 자료는 저장소에 포함되지 않습니다.

## 라이선스

MIT. 공식 PLAUD npm 패키지·Hermes와 해당 서비스의 이용 조건·라이선스는 각각 적용됩니다.
