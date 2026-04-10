import json
import os

from anthropic import Anthropic

from db import get_untranslated, upsert_post

_client: Anthropic | None = None


def _get_client() -> Anthropic:
    global _client
    if _client is None:
        _client = Anthropic()
    return _client


def _translate_batch(items: list[dict]):
    items_text = '\n\n'.join(
        f'{i + 1}. Title: {item["title"]}\n'
        f'Description: {item.get("description") or "(없음)"}'
        for i, item in enumerate(items)
    )

    message = _get_client().messages.create(
        model='claude-haiku-4-5-20251001',
        max_tokens=4096,
        messages=[{
            'role': 'user',
            'content': (
                '다음 영어 텍스트들을 자연스러운 한국어로 번역해주세요.\n'
                'JSON 배열만 응답하세요. 다른 텍스트는 포함하지 마세요.\n\n'
                '형식: [{"title_ko": "...", "description_ko": "..."}]\n\n'
                f'{items_text}'
            ),
        }],
    )

    text = message.content[0].text.strip()
    start = text.find('[')
    end = text.rfind(']') + 1
    if start == -1 or end == 0:
        raise ValueError('번역 응답에서 JSON을 찾을 수 없습니다')

    translations = json.loads(text[start:end])

    for i, item in enumerate(items):
        if i >= len(translations):
            break
        t = translations[i]
        upsert_post({
            **item,
            'title_ko': t.get('title_ko'),
            'description_ko': t.get('description_ko'),
            'translated': True,
        })


def translate_pending():
    if not os.getenv('ANTHROPIC_API_KEY'):
        print('[Translator] ANTHROPIC_API_KEY가 없어 번역을 건너뜁니다.')
        return

    pending = get_untranslated(limit=100)
    if not pending:
        print('[Translator] 번역할 항목이 없습니다.')
        return

    print(f'[Translator] {len(pending)}개 번역 시작...')

    BATCH = 10
    for i in range(0, len(pending), BATCH):
        batch = pending[i:i + BATCH]
        try:
            _translate_batch(batch)
            print(f'[Translator] 배치 {i // BATCH + 1} 완료 ({len(batch)}개)')
        except Exception as e:
            print(f'[Translator] 배치 오류: {e}')
