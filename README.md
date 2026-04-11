# openai-api-tester

OpenAI Responses API（および互換ゲートウェイ）の動作確認用スクリプトです。
テキスト生成・推論・ビジョン・ツール呼び出しをストリーミングで検証します。

## セットアップ

### 依存パッケージのインストール

```powershell
uv sync
```

### 環境変数の設定

`.env.example` をコピーして `.env` を作成し、各値を設定してください（推奨）:

```env
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-4.1-mini
```

環境変数を直接設定する場合:

```powershell
$env:OPENAI_BASE_URL = "https://api.openai.com/v1"
$env:OPENAI_API_KEY  = "..."
$env:OPENAI_MODEL    = "gpt-4.1-mini"
```

## 実行

```powershell
uv run python main.py
```

## テスト内容

| テスト | 概要 |
|--------|------|
| テキスト生成 | `text_queries` の各プロンプトに対してストリーミングで応答を取得 |
| 推論（Thinking） | `ThinkingPartDelta` を薄い色で表示 |
| ビジョン | [picsum.photos](https://picsum.photos) からランダム画像を取得し、内容を説明させる |
| ツール呼び出し | `run_python` ツールで Python コードを実行するエージェントをテスト |
