import os
import threading

from dotenv import load_dotenv

load_dotenv()

from flask import Flask, jsonify, request, send_from_directory
from apscheduler.schedulers.background import BackgroundScheduler

from db import init_db, get_posts
from collectors.product_hunt import collect as collect_ph
from collectors.hacker_news import collect as collect_hn
from translator import translate_pending

app = Flask(__name__, static_folder='public')


def run_all():
    print('\n[Scheduler] 수집 시작...')
    try:
        collect_ph()
    except Exception as e:
        print(f'[ProductHunt] 오류: {e}')
    try:
        collect_hn()
    except Exception as e:
        print(f'[HackerNews] 오류: {e}')
    try:
        translate_pending()
    except Exception as e:
        print(f'[Translator] 오류: {e}')
    print('[Scheduler] 완료\n')


@app.get('/')
def index():
    return send_from_directory('public', 'index.html')


@app.get('/api/posts')
def api_posts():
    source = request.args.get('source') or None
    limit = int(request.args.get('limit', 50))
    offset = int(request.args.get('offset', 0))
    posts = get_posts(source=source, limit=limit, offset=offset)
    return jsonify(posts)


@app.post('/api/refresh')
def api_refresh():
    threading.Thread(target=run_all, daemon=True).start()
    return jsonify({'message': '수집을 시작했습니다. 잠시 후 새로고침하세요.'})


if __name__ == '__main__':
    init_db()

    scheduler = BackgroundScheduler()
    scheduler.add_job(run_all, 'interval', hours=6, id='collect')
    scheduler.start()

    # 서버 시작 시 최초 수집
    threading.Thread(target=run_all, daemon=True).start()

    port = int(os.getenv('PORT', 3000))
    print(f'서버 시작: http://localhost:{port}')
    app.run(host='0.0.0.0', port=port, debug=False)
