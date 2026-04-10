import re
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

import requests

from db import upsert_post

HN_API = 'https://hacker-news.firebaseio.com/v0'


def _fetch_item(item_id: int) -> dict | None:
    try:
        resp = requests.get(f'{HN_API}/item/{item_id}.json', timeout=5)
        return resp.json()
    except Exception:
        return None


def collect() -> list[dict]:
    top_ids = requests.get(f'{HN_API}/topstories.json', timeout=10).json()[:20]
    show_ids = requests.get(f'{HN_API}/showstories.json', timeout=10).json()[:15]

    # 중복 제거, 순서 유지
    all_ids = list(dict.fromkeys(top_ids + show_ids))

    with ThreadPoolExecutor(max_workers=10) as ex:
        items = list(ex.map(_fetch_item, all_ids))

    posts = []
    for item in items:
        if not item or not item.get('title') or not item.get('url'):
            continue

        text = re.sub(r'<[^>]+>', '', item.get('text') or '')[:500].strip()

        tags = []
        title: str = item['title']
        if title.startswith('Show HN:'):
            tags.append('Show HN')
        elif title.startswith('Ask HN:'):
            tags.append('Ask HN')
        elif title.startswith('Tell HN:'):
            tags.append('Tell HN')

        post = {
            'id': f"hn_{item['id']}",
            'source': 'hackernews',
            'title': title,
            'description': text or None,
            'url': item['url'],
            'votes': item.get('score', 0),
            'thumbnail_url': None,
            'tags': tags,
            'author': item.get('by'),
            'created_at': (
                datetime.utcfromtimestamp(item['time']).isoformat()
                if item.get('time') else None
            ),
            'fetched_at': datetime.utcnow().isoformat(),
            'translated': False,
        }
        upsert_post(post)
        posts.append(post)

    print(f'[HackerNews] {len(posts)}개 수집 완료')
    return posts
