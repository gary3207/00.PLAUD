# Hermes PLAUD → Obsidian

> 🇺🇸 English: [README.en.md](README.en.md)

PLAUD의 Transcript·Summary·Highlights를 원문 보존형 Markdown으로 Obsidian에 가져오는 Hermes 플러그인입니다(수동 실행, 자동 예약 없음). 플랫폼별로 폴더를 나눠 관리합니다. 각 폴더는 단독으로 설치할 수 있어야 하므로 코드를 공유하지 않고 별도로 유지합니다.

| 플랫폼 | 폴더 | 설치 경로 | 상태 |
|---|---|---|---|
| Windows | [`windows/`](windows/README.md) | `gary3207/00.PLAUD/windows/source` | 운영 검증됨 (v1.0.1) |
| macOS | [`mac/`](mac/README.md) | `gary3207/00.PLAUD/mac/source` | 오프라인·격리 설치 검증, 원문 Import 실계정 미검증 ([검증 기록](mac/VERIFICATION.md)). 로컬 모델 처리 경로는 실계정 운영 중 |

Kanban 연결 플러그인은 각 폴더의 `source/kanban`에 있으며 별도로 설치합니다. Mac에는 녹음 오디오를 로컬 모델로 전사·화자 분리·요약하는 [로컬 처리](mac/README.md#로컬-처리-로컬-모델로-전사요약-mac-전용-선택) 경로가 추가로 있습니다.

## 구조 변경 안내

이전에는 Windows 코드가 저장소 루트의 `source/`에 있었습니다. 지금은 `windows/source/`입니다. 이전 `.../00.PLAUD/source`로 설치하던 명령은 새 경로로 바꿔야 하며, 이전 commit SHA를 `--ref`로 고정한 설치는 그대로 동작합니다.

## 라이선스

MIT ([LICENSE](LICENSE))
