# じゃんけんAPI — システム概要設計書

## システムの目的と主な機能
- 目的: WebブラウザやHTTPクライアントから「じゃんけん（グー/チョキ/パー）」を送信し、サーバ側でランダムなPC手と勝敗判定を行って結果（日本語メッセージ・戦績）を返す。
- 主な機能:
  - HTTP API: `POST /play`（JSONボディで手を送信）および互換の `GET /play/{user_hand}`。
  - ブラウザUI: `/ui` でプルダウン（絵文字）選択 → 自動でサーバへ POST → 結果を絵文字＋日本語で表示。
  - 戦績保持: サーバメモリ上のグローバル変数で累積（プロセス存続中のみ）。
  - ローカルHTTPS起動支援: 自己署名証明書生成スクリプトと起動バッチを提供。

## 使用されている主要な技術スタック
- 言語: Python 3.x（サーバ）、HTML/JavaScript（UI）
- フレームワーク/ライブラリ:
  - `FastAPI`（HTTP API実装）
  - `uvicorn`（ASGIサーバ、開発時の実行）
  - `pydantic`（リクエストボディのモデル検証）
  - `SQLAlchemy`（ORM） — 永続化とデータモデル管理に使用。DBファイル: `data.db`
  - `cryptography`（自己署名証明書生成スクリプトで使用）
- 運用スクリプト: `run_https.bat`（uvicorn を SSL で起動）
- ドキュメント: `README_HTTPS.md`（証明書作成と起動手順）

## フォルダ構成とその役割
- `venv/`
  - 仮想環境。ここに `main.py`（アプリ本体）が配置される構成。
- ルートファイル:
  - `venv/main.py` — アプリ本体（API と UI）。
  - `venv/main.py` — アプリ本体（API と UI）。
  - `data.db` — SQLite データベース（自動生成）。ORMモデル: `StatsModel`（勝敗集計）、`Match`（対戦履歴）。
  - `generate_selfsigned_cert.py` — `cryptography` を使った自己署名証明書生成スクリプト。
  - `run_https.bat` — 生成済み `cert.pem`/`key.pem` を使って `uvicorn` を SSL 起動するバッチ。
  - `README_HTTPS.md` — HTTPS 起動手順（OpenSSL 例等）。
  - `cert.pem`, `key.pem` —（生成済みの場合）ローカル開発用証明書／秘密鍵。

## データフローの概要
1. クライアントからの入力
   - ブラウザUI経由: ユーザが `/ui` のプルダウンで手を選択 → JavaScript が `fetch('/play', { method:'POST', body: JSON })` を発行。
   - 直接呼び出し: 外部クライアントが `POST /play`（JSON）または `GET /play/{hand}` を呼び出す。
2. サーバ処理（`venv/main.py`）
   - リクエスト受領 → 入力バリデーション（`PlayRequest` / pydantic） → `_judge_and_update(user_hand)` を実行。
   - 判定: PC手をランダム選択 → 勝敗判定 → グローバル `stats` を更新。
   - 出力: `your_hand`, `pc_hand`, `result`, `current_stats`, `message`（日本語文）を含む JSON を返却。
3. クライアント表示
   - ブラウザUI: 受け取った JSON から絵文字表示（ユーザ手/PC手）と `message` を描画。
   - APIクライアント: JSON を受け取り表示や保存が可能。

## 主要エンドポイント
- `GET /` — ウェルカムメッセージ。
- `POST /play` — JSON ボディ `{"user_hand":"rock|paper|scissors"}` を受け取り判定。
- `GET /play/{user_hand}` — 互換の簡易GET。
- `GET /ui` — 絵文字プルダウンの簡易HTML UI（選択時に自動送信）。

## 運用上の注意点 / 制約
- 戦績はメモリ内グローバル変数で永続化されない（プロセス停止でリセット）。
- 並列リクエストでのカウント競合の可能性（ロックなし）。
- 開発向けに自己署名証明書を使用しているため、ブラウザで警告が表示される。実運用では正規のCA証明書を使用すること。
- 本番では `--reload` を無効にしたり、プロセスマネージャを使用する等の設定が必要。

## 拡張案（短期的）
- 戦績をSQLiteやファイルに永続化する。`
- 同時リクエスト対策として排他ロック（スレッドロックやDBのトランザクション）を導入。
- UI改善: 絵文字を画像へ差替え、CSSで見た目調整。
- 証明書: `mkcert` を使いローカルCAを作成してブラウザ警告を回避。

---

**参照ファイル**
- アプリ本体: `venv/main.py`
- 証明書生成: `generate_selfsigned_cert.py`
- HTTPS起動バッチ: `run_https.bat`
- HTTPS手順: `README_HTTPS.md`

"システム概要設計書" を作成しました。必要ならこのファイルをPDF化する、あるいは永続化案の実装を進めます。