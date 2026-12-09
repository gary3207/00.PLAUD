#!/usr/bin/env bash
# Hourly local PLAUD job: new recordings -> local STT/diarization/Qwen summary (local-sync),
# then audio + ▶ links for any note still missing them (local-audio). Both steps are incremental.
# `hermes plaud` always prints JSON with exit 0, so the result is checked here and failures exit 1.
export PATH="/opt/homebrew/bin:$HOME/.local/bin:$HOME/.hermes/hermes-agent/.hermes/bin:$PATH"  # gateway has a minimal PATH
unset HERMES_HOME
sync_json=$(hermes plaud local-sync 2>&1 | tail -1)
audio_json=$(hermes plaud local-audio 2>&1 | tail -1)
/usr/bin/python3 - "$sync_json" "$audio_json" <<'EOF'
import json, sys
def load(raw):
    try:
        return json.loads(raw)
    except ValueError:
        return {'success': False, 'error': raw[-300:] or 'NO_OUTPUT'}
sync, audio = load(sys.argv[1]), load(sys.argv[2])
problems = []
for name, r in (('local-sync', sync), ('local-audio', audio)):
    if r.get('success') is False:
        problems.append(f"{name}: {r.get('error')}")
    for f in r.get('failed') or []:
        problems.append(f"{name}: {f.get('id', '?')} {f.get('error', f)}")
for p in sync.get('summary_pending') or []:
    problems.append(f"요약 보류(Qwen 서버 확인): {p.get('id')} {p.get('error')}")
print(f"PLAUD 로컬 처리 — 새로 처리 {sync.get('processed', 0)}건, 변경 없음 {sync.get('skipped', 0)}건, "
      f"오디오 첨부 {audio.get('attached', 0)}건, 화자 이름 반영 {sync.get('speaker_notes_updated', 0)}건")
for p in problems:
    print('❌ ' + p)
sys.exit(1 if problems else 0)
EOF
