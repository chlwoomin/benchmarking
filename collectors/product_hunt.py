import os
from datetime import datetime

import requests

from db import upsert_post

PRODUCT_HUNT_API = 'https://api.producthunt.com/v2/api/graphql'

QUERY = '''
{
  posts(first: 20, order: VOTES) {
    edges {
      node {
        id
        name
        tagline
        description
        votesCount
        url
        thumbnail { url }
        topics { edges { node { name } } }
        user { name }
        createdAt
      }
    }
  }
}
'''


def collect() -> list[dict]:
    token = os.getenv('PRODUCT_HUNT_TOKEN')
    if not token:
        print('[ProductHunt] PRODUCT_HUNT_TOKEN이 없어 건너뜁니다.')
        return []

    resp = requests.post(
        PRODUCT_HUNT_API,
        json={'query': QUERY},
        headers={'Authorization': f'Bearer {token}'},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()

    if 'errors' in data:
        raise RuntimeError(f"GraphQL 오류: {data['errors']}")

    posts = []
    for edge in data['data']['posts']['edges']:
        node = edge['node']
        parts = [node.get('tagline') or '', node.get('description') or '']
        description = '\n\n'.join(p for p in parts if p.strip())

        post = {
            'id': f"ph_{node['id']}",
            'source': 'producthunt',
            'title': node['name'],
            'description': description or None,
            'url': node['url'],
            'votes': node.get('votesCount', 0),
            'thumbnail_url': (node.get('thumbnail') or {}).get('url'),
            'tags': [e['node']['name'] for e in node.get('topics', {}).get('edges', [])],
            'author': (node.get('user') or {}).get('name'),
            'created_at': node.get('createdAt'),
            'fetched_at': datetime.utcnow().isoformat(),
            'translated': False,
        }
        upsert_post(post)
        posts.append(post)

    print(f'[ProductHunt] {len(posts)}개 수집 완료')
    return posts
