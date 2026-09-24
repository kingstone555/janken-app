from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import random
from pydantic import BaseModel

from pathlib import Path
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# When the app file is top-level, base path is the repo root
BASE_PATH = Path(__file__).resolve().parent
DB_PATH = BASE_PATH / "data.db"
DB_URL = f"sqlite:///{DB_PATH.as_posix()}"

engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class StatsModel(Base):
	__tablename__ = "stats"
	id = Column(Integer, primary_key=True)
	win = Column(Integer, default=0)
	lose = Column(Integer, default=0)
	draw = Column(Integer, default=0)


class Match(Base):
	__tablename__ = "matches"
	id = Column(Integer, primary_key=True)
	timestamp = Column(DateTime, default=datetime.utcnow)
	user_hand = Column(String(32))
	pc_hand = Column(String(32))
	result = Column(String(16))


Base.metadata.create_all(engine)

app = FastAPI()

# Ensure a single stats row exists
def _ensure_stats_row(session):
	s = session.query(StatsModel).get(1)
	if not s:
		s = StatsModel(id=1, win=0, lose=0, draw=0)
		session.add(s)
		session.commit()
		session.refresh(s)
	return s



@app.get("/")
def read_root():
		return {"message": "じゃんけんAPIへようこそ！ /play に POST で対戦データを送ってね。UIは /ui"}


class PlayRequest(BaseModel):
		user_hand: str


def _judge_and_update(user_hand: str):
	hands = ["rock", "paper", "scissors"]

	# 判定ロジックはここで行う（入力が不正ならエラーを返す）
	if user_hand not in hands:
		return {"error": "rock, paper, scissors のどれかを選んでね"}

	pc_hand = random.choice(hands)

	if user_hand == pc_hand:
		result = "draw"
	elif (user_hand == "rock" and pc_hand == "scissors") or \
		 (user_hand == "scissors" and pc_hand == "paper") or \
		 (user_hand == "paper" and pc_hand == "rock"):
		result = "win"
	else:
		result = "lose"

	# DB に保存／更新
	session = SessionLocal()
	try:
		stats_row = _ensure_stats_row(session)

		# update aggregate stats
		if result == "win":
			stats_row.win += 1
		elif result == "lose":
			stats_row.lose += 1
		else:
			stats_row.draw += 1

		# record match
		m = Match(user_hand=user_hand, pc_hand=pc_hand, result=result)
		session.add(m)
		session.add(stats_row)
		session.commit()
		session.refresh(stats_row)

		# 日本語表現に変換
		ja_hand = {"rock": "グー", "scissors": "チョキ", "paper": "パー"}
		ja_result = {"win": "あなたの勝ちです", "lose": "あなたの負けです", "draw": "引き分けです"}

		message = f"あなたの手は{ja_hand.get(user_hand, user_hand)}、コンピュータの手は{ja_hand.get(pc_hand, pc_hand)}。{ja_result.get(result, result)} 現在の戦績：{stats_row.win}勝{stats_row.lose}敗{stats_row.draw}分け。"

		current_stats = {"win": stats_row.win, "lose": stats_row.lose, "draw": stats_row.draw}

		return {
			"your_hand": user_hand,
			"pc_hand": pc_hand,
			"result": result,
			"current_stats": current_stats,
			"message": message
		}
	finally:
		session.close()



@app.post("/play")
def play_post(payload: PlayRequest):
		"""JSON ボディで {"user_hand": "rock|paper|scissors"} を受け取るエンドポイント"""
		return _judge_and_update(payload.user_hand)


@app.get("/play/{user_hand}")
def play_get(user_hand: str):
		"""従来の GET 形式も互換で残す（/play/rock など）"""
		return _judge_and_update(user_hand)


@app.get("/ui")
def ui():
		html = """
		<!doctype html>
		<html>
		<head>
			<meta charset="utf-8">
			<title>じゃんけん</title>
		</head>
		<body>
			<h1>じゃんけん</h1>
			<label for="hand">手を選んでください：</label>
			<select id="hand" aria-label="じゃんけんの手">
				<option value="" selected disabled>選んでください</option>
				<option value="rock">✊</option>
				<option value="scissors">✌️</option>
				<option value="paper">✋</option>
			</select>
			<button id="play" style="display:none">送信</button>
			<div id="result"></div>

			<script>
				const emoji = { rock: '✊', scissors: '✌️', paper: '✋' };

				let audioCtx = null;
				function getAudioContext() {
					if (!audioCtx) {
						const AudioContext = window.AudioContext || window.webkitAudioContext;
						if (AudioContext) {
							audioCtx = new AudioContext();
						}
					}
					if (audioCtx && audioCtx.state === 'suspended') {
						audioCtx.resume();
					}
					return audioCtx;
				}

				function playSound(result) {
					const ctx = getAudioContext();
					if (!ctx) return;

					const now = ctx.currentTime;

					if (result === 'win') {
						// 勝ち: 明るいチャイム・ファンファーレ (C5, E5, G5, C6)
						const notes = [523.25, 659.25, 783.99, 1046.50];
						notes.forEach((freq, idx) => {
							const osc = ctx.createOscillator();
							const gain = ctx.createGain();
							osc.type = 'triangle';
							osc.frequency.setValueAtTime(freq, now + idx * 0.12);

							gain.gain.setValueAtTime(0, now + idx * 0.12);
							gain.gain.linearRampToValueAtTime(0.2, now + idx * 0.12 + 0.02);
							gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.12 + 0.35);

							osc.connect(gain);
							gain.connect(ctx.destination);

							osc.start(now + idx * 0.12);
							osc.stop(now + idx * 0.12 + 0.35);
						});
					} else if (result === 'lose') {
						// 負け: 下降音 (G4 -> Eb4 -> C4 -> B3)
						const notes = [392.00, 311.13, 261.63, 246.94];
						notes.forEach((freq, idx) => {
							const osc = ctx.createOscillator();
							const gain = ctx.createGain();
							osc.type = 'sawtooth';
							osc.frequency.setValueAtTime(freq, now + idx * 0.18);

							gain.gain.setValueAtTime(0, now + idx * 0.18);
							gain.gain.linearRampToValueAtTime(0.12, now + idx * 0.18 + 0.03);
							gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.18 + 0.32);

							osc.connect(gain);
							gain.connect(ctx.destination);

							osc.start(now + idx * 0.18);
							osc.stop(now + idx * 0.18 + 0.32);
						});
					} else if (result === 'draw') {
						// 引き分け: ポロン音 (E4, G4)
						const notes = [329.63, 392.00];
						notes.forEach((freq, idx) => {
							const osc = ctx.createOscillator();
							const gain = ctx.createGain();
							osc.type = 'sine';
							osc.frequency.setValueAtTime(freq, now + idx * 0.15);

							gain.gain.setValueAtTime(0, now + idx * 0.15);
							gain.gain.linearRampToValueAtTime(0.2, now + idx * 0.15 + 0.02);
							gain.gain.exponentialRampToValueAtTime(0.001, now + idx * 0.15 + 0.25);

							osc.connect(gain);
							gain.connect(ctx.destination);

							osc.start(now + idx * 0.15);
							osc.stop(now + idx * 0.15 + 0.25);
						});
					}
				}

				async function sendHand(hand){
					// ユーザー操作時にコンテキストをアクティブにしておく
					getAudioContext();

					const res = await fetch('/play', {
						method: 'POST',
						headers: { 'Content-Type': 'application/json' },
						body: JSON.stringify({ user_hand: hand })
					});
					const data = await res.json();
					const userEmoji = emoji[data.your_hand] || data.your_hand;
					const pcEmoji = emoji[data.pc_hand] || data.pc_hand;
					const msg = data.message || JSON.stringify(data, null, 2);
					document.getElementById('result').innerHTML = `
						<div style="font-size:72px;">${userEmoji} <span style="font-size:24px;">あなた</span> 　vs　 ${pcEmoji} <span style="font-size:24px;">コンピュータ</span></div>
						<div style="margin-top:8px; font-size:18px;">${msg}</div>
						<pre style="margin-top:8px;">${JSON.stringify(data.current_stats, null, 2)}</pre>
					`;

					if (data.result) {
						playSound(data.result);
					}
				}

				// セレクトの変更で即時送信（空の値は送らない）
				const select = document.getElementById('hand');
				select.addEventListener('change', function(){
					if (this.value) sendHand(this.value);
				});
			</script>
		</body>
		</html>
		"""
		return HTMLResponse(content=html, status_code=200)


@app.get("/history")
def history():
		"""対戦履歴をHTMLで表示するページ（最新100件）"""
		session = SessionLocal()
		try:
				matches = session.query(Match).order_by(Match.id.desc()).limit(100).all()
		finally:
				session.close()

		ja_hand = {"rock": "グー", "scissors": "チョキ", "paper": "パー"}
		ja_result = {"win": "勝ち", "lose": "負け", "draw": "引き分け"}

		rows = []
		for m in matches:
				ts = m.timestamp.strftime("%Y-%m-%d %H:%M:%S") if m.timestamp else ""
				user = ja_hand.get(m.user_hand, m.user_hand)
				pc = ja_hand.get(m.pc_hand, m.pc_hand)
				res = ja_result.get(m.result, m.result)
				rows.append(f"<tr><td>{ts}</td><td style=\"font-size:24px;\">{user}</td><td style=\"font-size:24px;\">{pc}</td><td>{res}</td></tr>")

		html = f"""
		<!doctype html>
		<html>
		<head>
			<meta charset="utf-8">
			<title>じゃんけん - 対戦履歴</title>
			<style>
				table {{ border-collapse: collapse; width: 100%; }}
				th, td {{ border: 1px solid #ccc; padding: 8px; text-align: left; }}
				th {{ background: #f7f7f7; }}
			</style>
		</head>
		<body>
			<h1>対戦履歴（最新100件）</h1>
			<p><a href="/ui">戻る</a></p>
			<table>
				<thead><tr><th>日時</th><th>あなた</th><th>コンピュータ</th><th>結果</th></tr></thead>
				<tbody>
					{''.join(rows)}
				</tbody>
			</table>
		</body>
		</html>
		"""

		return HTMLResponse(content=html, status_code=200)
