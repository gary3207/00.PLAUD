import unittest

from plaud_obsidian import speakers


BODY = ('### 00:00:05 - 00:00:13 · HJ [[a.mp3#t=5,14|▶]]\n\n'
        '네 안녕하세요. 10월 DRCC 운영 미팅을 시작하겠습니다.\n\n'
        '### 00:00:20 - 00:00:30 · 화자2 [[a.mp3#t=20,31|▶]]\n\n'
        'Okay, so the capacity status is flat compared with last month.\n\n'
        '### 00:00:40 - 00:00:41 · 화자2 [[a.mp3#t=40,42|▶]]\n\n'
        'OK.\n'
        '\n<!-- speakers-applied: {} -->\n<!-- speaker-turns: S1 S2 S2 -->\n')


def fake(text):
    return f'[KO]{text[:6]}'


class TranslationLines(unittest.TestCase):
    def test_english_turn_gets_korean_line_below_and_korean_turn_does_not(self):
        out = speakers.add_translations(BODY, fake)
        self.assertIn('so the capacity status is flat compared with last month.\n\n> **[한글 번역]** [KO]Okay, ', out)
        self.assertNotIn('[한글 번역]** [KO]네 안녕', out)
        self.assertNotIn('[한글 번역]** [KO]OK.', out)  # too short to be worth translating

    def test_idempotent_and_survives_speaker_rename(self):
        once = speakers.add_translations(BODY, fake)
        calls = []
        self.assertEqual(speakers.add_translations(once, lambda t: calls.append(t) or 'x'), once)
        self.assertEqual(calls, [])
        meta_text = '---\nspeaker_S1: "HJ"\nspeaker_S2: "화자2"\n---\n\n' + once
        renamed, _, changed = speakers.sync_names(meta_text.replace('"HJ"', '"김철수"'))
        self.assertTrue(changed)
        self.assertIn('> **[한글 번역]** [KO]Okay, ', renamed)

    def test_transcript_for_llm_ignores_translation_lines(self):
        from plaud_obsidian import local_pipeline
        note = speakers.dump_front({}, speakers.add_translations(BODY, fake))
        self.assertNotIn('한글 번역', local_pipeline.transcript_for_llm(note))


if __name__ == '__main__':
    unittest.main()
