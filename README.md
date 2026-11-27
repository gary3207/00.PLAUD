# Hermes PLAUD → Obsidian

PLAUD의 Transcript·Summary·Highlights를 원문 보존형 Markdown으로 Obsidian에 가져오는 Hermes 플러그인입니다(수동 실행, 자동 예약 없음). 플랫폼별로 폴더를 나눠 관리합니다. 각 폴더는 단독으로 설치할 수 있어야 하므로 코드를 공유하지 않고 별도로 유지합니다.

| 플랫폼 | 폴더 | 설치 경로 | 상태 |
|---|---|---|---|
| Windows | [`windows/`](windows/README.md) | `gary3207/Hermes_Plugin_00.PLAUD/windows/source` | 운영 검증됨 (v1.0.1) |
| macOS | [`mac/`](mac/README.md) | `gary3207/Hermes_Plugin_00.PLAUD/mac/source` | 오프라인·격리 설치 검증, 실계정 미검증 ([검증 기록](mac/VERIFICATION.md)) |

Kanban 연결 플러그인은 각 폴더의 `source/kanban`에 있으며 별도로 설치합니다.

## 구조 변경 안내

이전에는 Windows 코드가 저장소 루트의 `source/`에 있었습니다. 지금은 `windows/source/`입니다. 이전 `.../Hermes_Plugin_00.PLAUD/source`로 설치하던 명령은 새 경로로 바꿔야 하며, 이전 commit SHA를 `--ref`로 고정한 설치는 그대로 동작합니다.

## 라이선스

MIT ([LICENSE](LICENSE))
