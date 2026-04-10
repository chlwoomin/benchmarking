# 테크 다이제스트

Product Hunt & Y Combinator(HackerNews) 최신 글을 자동 수집해 한국어로 번역해주는 개인용 서비스.

## 설치

```bash
pip install -r requirements.txt
```

## 환경 설정

```bash
cp .env.example .env
```

`.env` 파일을 열어 아래 두 값을 채웁니다:

| 키 | 발급 경로 |
|---|---|
| `PRODUCT_HUNT_TOKEN` | https://www.producthunt.com/v2/oauth/applications → 앱 생성 → Developer Token |
| `ANTHROPIC_API_KEY` | https://console.anthropic.com/ |

> Product Hunt 토큰 없이도 실행 가능합니다 (HackerNews만 수집).

## 실행

```bash
python app.py
```

브라우저에서 http://localhost:3000 접속.

## 동작 방식

- 서버 시작 시 즉시 1회 수집
- 이후 **6시간마다** 자동 수집
- 화면 상단 **새로고침** 버튼으로 수동 수집 가능
- Claude Haiku로 제목·설명을 한국어 번역 (10개씩 배치 처리)
- 데이터는 `data/posts.db` (SQLite)에 저장, 최대 500개 유지

## 파일 구조

```
├── app.py                    # Flask 서버 + 스케줄러
├── db.py                     # SQLite 데이터 접근
├── translator.py             # Claude API 번역
├── collectors/
│   ├── product_hunt.py       # Product Hunt GraphQL API
│   └── hacker_news.py        # HackerNews API
├── public/
│   └── index.html            # 프론트엔드
├── requirements.txt
└── .env.example
```
