"""Local pipeline: synthetic recordings only; no PLAUD account, network, model or Keychain."""
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from plaud_obsidian import local_pipeline as lp, local_stt, speakers

RID1, RID2, RID3 = 'f_' + '1' * 32, 'f_' + '2' * 32, 'f_' + '3' * 32


class FakeSource:
    def __init__(self, records):
        self.records = records

    def list_records(self):
        return self.records


def record(rid, folder, title='10-29 회의', duration=1000):
    return {'id': rid, 'title': title, 'start_at': '2026-10-29T05:01:37', 'created_at': '2026-10-29T05:01:37',
            'duration': duration, 'folder': folder}


class SttParsing(unittest.TestCase):
    def test_parse_and_merge(self):
        out = 'segments: 1\nwords: 4\n  [   0.00 ->    0.50] 안녕\n  [   0.60 ->    1.00] 하세요\n  [   6.00 ->    6.50] 네\n  [  30.00 ->   30.50] 끝\n  realtime: 1x\n'
        words = local_stt.parse_words(out)
        self.assertEqual([w['text'] for w in words], ['안녕', '하세요', '네', '끝'])
        diar = 'speaker segments: 3\n  [   0.00 ->   20.00] S2\n  [  20.50 ->   40.00] S3\n  [   5.00 ->    6.00] S9\n'
        segments = local_stt.parse_segments(diar)
        self.assertEqual(len(segments), 3)
        turns = local_stt.build_turns(words, segments)
        # S9 has 1 s of speech: dropped as spurious, so "네" stays with S1; a >3 s pause starts a new turn; ids by first appearance
        self.assertEqual([(t['speaker'], t['text']) for t in turns], [('S1', '안녕 하세요'), ('S1', '네'), ('S2', '끝')])

    def test_nonzero_exit_with_words_is_kept_and_reported(self):
        out = 'run: output truncated: decode hit the cap\nsegments: 1\nwords: 1\n  [   0.00 ->    0.50] 안녕\n'
        with unittest.mock.patch.object(local_stt, 'run', return_value=out):
            words, warnings = local_stt.transcribe('cli', 'm', 'w')
        self.assertEqual((len(words), warnings), (1, ['output truncated: decode hit the cap']))
        with unittest.mock.patch.object(local_stt, 'run', return_value='run: failed\n'):
            with self.assertRaises(RuntimeError):
                local_stt.transcribe('cli', 'm', 'w')

    def test_model_commands_use_lmc_profiles(self):
        with unittest.mock.patch.object(local_stt.subprocess, 'run') as run:  # STT: resident server, else lmc 'stt'
            run.return_value = unittest.mock.Mock(returncode=0, stdout='words: 0\n')
            local_stt.transcribe('/test/transcribe-cli', 'model', 'speech.wav')
            argv = run.call_args.args[0]
            self.assertEqual(argv[:5], ['/usr/bin/python3', '-I', str(local_stt.STT_CLIENT), '--cli', '/test/transcribe-cli'])
        for func, profile, stdout in ((local_stt.diarize, 'nemotron-diar', 'speaker segments: 0\n'),):
            with self.subTest(profile=profile), unittest.mock.patch.object(local_stt.subprocess, 'run') as run:
                run.return_value = unittest.mock.Mock(returncode=0, stdout=stdout)
                func('/test/transcribe-cli', 'model', 'speech.wav')
                argv = run.call_args.args[0]
                self.assertEqual(argv[:7], ['/usr/bin/python3', '-I', str(Path.home() /
                    'Hermes/Projects/00.Agent/00.Local_Model_Control/source/lmc.py'),
                    'run', profile, '--', '/test/transcribe-cli'])

    def test_guard_refusal_is_not_a_partial_transcript_or_memory_diagnosis(self):
        with unittest.mock.patch.object(local_stt.subprocess, 'run') as run:
            run.return_value = unittest.mock.Mock(returncode=75, stdout='words: 0\n', stderr='lmc: bad profile')
            with self.assertRaisesRegex(RuntimeError, '^LOCAL_STT_GUARD_REFUSED$'):
                local_stt.transcribe('cli', 'm', 'w')

    def test_no_words_no_turns(self):
        self.assertEqual(local_stt.build_turns([], []), [])


class SpeakerNames(unittest.TestCase):
    def notes(self):
        turns = [{'speaker': 'S1', 'start': 1, 'end': 3, 'text': '시작합니다'}, {'speaker': 'S2', 'start': 5, 'end': 8, 'text': '네'},
                 {'speaker': 'S1', 'start': 40, 'end': 50, 'text': '다음 안건'}]
        transcript = lp.render_transcript(record(RID1, 'Oracle'), turns, 'h')
        summary = lp.render_summary(record(RID1, 'Oracle'), '## 할 일\n- 화자2가 공유 @화자2\n- 화자1은 확인 (화자10 아님)', 'h')
        return transcript, summary

    def test_one_place_rename_updates_transcript_and_summary(self):
        t, s = self.notes()
        t = speakers.set_name(t, 'S2', '홍길동')
        t2, s2, changed = speakers.sync_names(t, s)
        self.assertTrue(changed)
        self.assertIn('· 홍길동\n', t2)
        self.assertEqual(t2.count('· 화자1\n'), 2)
        self.assertIn('홍길동가 공유 @홍길동', s2)
        self.assertIn('화자1은 확인 (화자10 아님)', s2)
        self.assertEqual(speakers.sync_names(t2, s2)[2], False)  # idempotent

    def test_hand_edited_line_survives_a_later_rename(self):
        t, s = self.notes()
        t = t.replace('### 00:00:40 - 00:00:50 · 화자1', '### 00:00:40 - 00:00:50 · 김철수')  # only this line is corrected by hand
        t = speakers.set_name(t, 'S1', '이영희')
        t2, _, _ = speakers.sync_names(t, s)
        self.assertIn('00:00:01 - 00:00:03 · 이영희\n', t2)
        self.assertIn('00:00:40 - 00:00:50 · 김철수\n', t2)

    def test_headings_have_no_marker_and_ids_live_in_one_footer(self):
        t, _ = self.notes()
        self.assertNotIn('<!--S', t)
        self.assertEqual(t.count('<!--'), 2)  # speakers-applied + speaker-turns footers only
        self.assertIn('<!-- speaker-turns: S1 S2 S1 -->', t)

    def test_legacy_markers_are_converted_and_still_renamable(self):
        t, s = self.notes()
        legacy = t.replace('· 화자1\n', '· 화자1 <!--S1-->\n').replace('· 화자2\n', '· 화자2 <!--S2-->\n')
        legacy = legacy.replace('<!-- speaker-turns: S1 S2 S1 -->\n', '')
        converted, _, changed = speakers.sync_names(legacy, s)
        self.assertTrue(changed)
        self.assertNotIn('<!--S', converted)
        self.assertIn('<!-- speaker-turns: S1 S2 S1 -->', converted)
        renamed, _, _ = speakers.sync_names(speakers.set_name(converted, 'S2', '홍길동'), s)
        self.assertIn('00:00:05 - 00:00:08 · 홍길동\n', renamed)

    def test_added_heading_falls_back_to_unique_names(self):
        t, s = self.notes()
        t = t.replace('\n<!-- speaker-turns', '\n### 00:01:00 - 00:01:02 · 화자2\n\n추가\n\n<!-- speaker-turns', 1)  # ids no longer line up
        t2, _, _ = speakers.sync_names(speakers.set_name(t, 'S2', '박민수'), s)
        self.assertEqual(t2.count('· 박민수\n'), 2)

    def test_old_warning_text_is_replaced(self):
        t, s = self.notes()
        old = t.replace('\n### 00:00:01', '\n> [!warning] 일부 구간 누락 가능: STT가 output truncated: x 반복·잡음 구간의 단어가 빠졌을 수 있으니 원본 오디오로 확인하세요.\n\n### 00:00:01', 1)
        new, _, changed = speakers.sync_names(old, s)
        self.assertTrue(changed)
        self.assertNotIn('output truncated', new)
        self.assertIn(speakers.WARNING_TEXT, new)

    def test_play_links_are_idempotent_and_survive_rename(self):
        t, s = self.notes()
        meta, body = speakers.parse_front(t)
        linked = speakers.dump_front(meta, speakers.add_play_links(body, 'rec.mp3'))
        self.assertIn('### 00:00:01 - 00:00:03 · 화자1 [[rec.mp3#t=1,4|▶]]', linked)
        self.assertIn('### 00:00:05 - 00:00:08 · 화자2 [[rec.mp3#t=5,9|▶]]', linked)
        again = speakers.dump_front(meta, speakers.add_play_links(speakers.parse_front(linked)[1], 'rec.mp3'))
        self.assertEqual(again, linked)
        renamed, _, _ = speakers.sync_names(speakers.set_name(linked, 'S2', '홍길동'), s)
        self.assertIn('· 홍길동 [[rec.mp3#t=5,9|▶]]', renamed)
        self.assertIn('· 화자1 [[rec.mp3#t=1,4|▶]]', renamed)
        self.assertIn('[00:00:05] 홍길동: 네', lp.transcript_for_llm(renamed))  # the link never leaks into the LLM text

    def test_check_links_only_in_confirm_section_and_idempotent(self):
        body = '## 안건별\n\n- 08:07 언급 아님 (00:01:00)\n\n## 확인 필요\n\n1. "솔트리온" (00:08:07)\n2. "A / B" (00:14:56 / 00:21:15) (5:30)\n'
        once = speakers.link_checks(body, 'rec.mp3')
        self.assertIn('- 08:07 언급 아님 (00:01:00)', once)  # outside the section: untouched
        self.assertIn('(00:08:07 [[rec.mp3#t=487,497|▶]])', once)
        self.assertIn('(00:14:56 [[rec.mp3#t=896,906|▶]] / 00:21:15 [[rec.mp3#t=1275,1285|▶]])', once)
        self.assertIn('(5:30 [[rec.mp3#t=330,340|▶]])', once)
        self.assertEqual(speakers.link_checks(once, 'rec.mp3'), once)

    def test_swap_names_in_one_pass(self):
        t, s = self.notes()
        t = speakers.set_name(speakers.set_name(t, 'S1', '화자2'), 'S2', '화자1')
        t2, s2, _ = speakers.sync_names(t, s)
        self.assertIn('00:00:01 - 00:00:03 · 화자2\n', t2)
        self.assertIn('00:00:05 - 00:00:08 · 화자1\n', t2)
        self.assertIn('화자1가 공유 @화자1', s2)

    def test_obsidian_rewritten_frontmatter_is_still_read(self):
        t, s = self.notes()
        t = t.replace('speaker_S2: "화자2"', "speaker_S2: '박민수'").replace('plaud_record_id: "%s"' % RID1, 'plaud_record_id: %s' % RID1)
        meta, _ = speakers.parse_front(t)
        self.assertEqual(meta['plaud_record_id'], RID1)
        self.assertIn('· 박민수\n', speakers.sync_names(t, s)[0])


class IncrementalSync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.personal, self.oracle = base / 'Personal_Notes', base / 'Oracle_Notes'
        self.personal.mkdir()
        self.oracle.mkdir()
        (base / 'state').mkdir()
        self.settings = {'state': str(base / 'state'), 'vault': str(self.oracle), 'output': 'x',
                         'local': {'destinations': {'Personal': str(self.personal), 'Oracle': str(self.oracle)}}}
        self.stt_calls = []
        self.warnings = []

    def tearDown(self):
        self.tmp.cleanup()

    def stt(self, rec, work):
        self.stt_calls.append(rec['id'])
        return [{'speaker': 'S1', 'start': 0, 'end': 5, 'text': '안녕하세요'}, {'speaker': 'S2', 'start': 6, 'end': 9, 'text': '네'}], self.warnings

    def run_sync(self, records, summarizer=lambda text: '## 한 줄 요약\n요약'):
        return lp.local_sync(self.settings, FakeSource(records), stt=self.stt, summarizer=summarizer)

    def test_routing_layout_and_incremental_skip(self):
        records = [record(RID1, 'Personal'), record(RID2, 'Oracle'), record(RID3, 'Other')]
        first = self.run_sync(records)
        self.assertEqual((first['processed'], first['skipped'], first['unmapped']), (2, 0, 1))
        self.assertEqual(sorted(p.name for p in (self.oracle / 'Meeting Minutes/2026/10').glob('*.md')),
                         ['2026-10-29 05-01-37 - 10-29 회의 - Summary.md', '2026-10-29 05-01-37 - 10-29 회의 - Transcript.md'])
        self.assertTrue(list((self.personal / 'Meeting Minutes/2026/10').glob('*Transcript.md')))
        second = self.run_sync(records)
        self.assertEqual((second['processed'], second['skipped']), (0, 2))
        self.assertEqual(self.stt_calls, [RID1, RID2])  # nothing re-transcribed

    def test_new_recording_only_is_processed(self):
        self.run_sync([record(RID1, 'Oracle')])
        report = self.run_sync([record(RID1, 'Oracle'), record(RID2, 'Oracle', title='11-02 회의')])
        self.assertEqual((report['processed'], report['skipped']), (1, 1))
        self.assertEqual(self.stt_calls, [RID1, RID2])

    def test_summary_failure_keeps_transcript_and_retries_without_stt(self):
        def down(text):
            raise RuntimeError('LOCAL_LLM_UNAVAILABLE')
        first = self.run_sync([record(RID1, 'Oracle')], summarizer=down)
        self.assertEqual(first['summary_pending'][0]['error'], 'LOCAL_LLM_UNAVAILABLE')
        self.assertFalse(list(self.oracle.rglob('*Summary.md')))
        second = self.run_sync([record(RID1, 'Oracle')])
        self.assertEqual(second['processed'], 1)
        self.assertTrue(list(self.oracle.rglob('*Summary.md')))
        self.assertEqual(self.stt_calls, [RID1])

    def test_rename_applies_on_next_sync_without_reprocessing(self):
        self.run_sync([record(RID1, 'Oracle')])
        note = next(self.oracle.rglob('*Transcript.md'))
        note.write_text(speakers.set_name(note.read_text(encoding='utf-8'), 'S1', '손주환'), encoding='utf-8')
        report = self.run_sync([record(RID1, 'Oracle')])
        self.assertEqual(report['speaker_notes_updated'], 1)
        self.assertIn('· 손주환\n', note.read_text(encoding='utf-8'))
        self.assertEqual(self.stt_calls, [RID1])

    def test_truncated_stt_keeps_transcript_with_warning(self):
        self.warnings = ['output truncated: decode hit the context/generation cap before end-of-stream']
        self.assertEqual(self.run_sync([record(RID1, 'Oracle')])['failed'], [])
        self.assertIn('일부 구간 누락 가능', next(self.oracle.rglob('*Transcript.md')).read_text(encoding='utf-8'))

    def test_attach_audio_adds_file_and_links_once(self):
        self.run_sync([record(RID1, 'Oracle')])
        fake_src = type('S', (), {'transport': type('T', (), {'call': staticmethod(lambda name, args: {'presigned_url': 'https://x/a.mp3'})})})
        def fake_download(url, target):
            Path(target).write_bytes(b'mp3')
        def fake_mp3(ffmpeg, source, target, kbps=32):
            Path(target).write_bytes(b'small')
        with unittest.mock.patch.object(lp, 'download', fake_download), unittest.mock.patch.object(lp.local_stt, 'to_mp3', fake_mp3):
            first = lp.attach_audio(self.settings, fake_src(), only={RID1})
            second = lp.attach_audio(self.settings, fake_src())
        self.assertEqual((first['attached'], first['failed'], second['attached'], second['skipped']), (1, [], 0, 1))
        audio = self.oracle / 'Meeting Minutes/_audio/2026/10' / (RID1 + '.mp3')
        self.assertEqual(audio.read_bytes(), b'small')
        note = next(self.oracle.rglob('*Transcript.md')).read_text(encoding='utf-8')
        self.assertIn('plaud_audio: "Meeting Minutes/_audio/2026/10/%s.mp3"' % RID1, note)
        self.assertEqual(note.count('|▶]]'), 2)

    def test_destinations_required(self):
        with self.assertRaises(RuntimeError):
            lp.local_sync({'state': '/x', 'local': {}}, FakeSource([]))


class LocalLlmModelName(unittest.TestCase):
    """Loopback stand-in for Splash: lists its model ids and rejects any other model name with 404."""

    def setUp(self):
        import http.server, json, threading

        class Handler(http.server.BaseHTTPRequestHandler):
            def reply(self, code, data):
                raw = json.dumps(data).encode()
                self.send_response(code)
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                self.reply(200, {'data': [{'id': 'Qwen4-35B-A3B'}, {'id': 'alias/Qwen4'}]})

            def do_POST(self):
                model = json.loads(self.rfile.read(int(self.headers['Content-Length'])))['model']
                if model in ('Qwen4-35B-A3B', 'alias/Qwen4'):
                    self.reply(200, {'choices': [{'message': {'content': '<think>x</think>요약'}}]})
                else:
                    self.reply(404, {'error': {'message': f'model {model} not found'}})

            def log_message(self, format, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = f'http://127.0.0.1:{self.server.server_address[1]}/v1/chat/completions'

    def test_chat_uses_the_served_model_name(self):
        self.assertEqual(lp.chat(self.url, 's', 'u'), '요약')

    def test_http_error_reports_the_server_reason(self):
        with unittest.mock.patch.object(lp, 'served_model', return_value='local'):
            with self.assertRaisesRegex(RuntimeError, '^LOCAL_LLM_HTTP_404: .*model local not found'):
                lp.chat(self.url, 's', 'u')

    def test_server_down_is_unavailable(self):
        url = self.url
        self.server.shutdown()
        self.server.server_close()
        with self.assertRaisesRegex(RuntimeError, '^LOCAL_LLM_UNAVAILABLE$'):
            lp.chat(url, 's', 'u')


if __name__ == '__main__':
    unittest.main()
