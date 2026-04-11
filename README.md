# openai-api-tester

## Run

`.env` を使う場合（推奨）:

```env
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-4.1-mini
```

```powershell
uv run python main.py
```

環境変数で渡す場合:

```powershell
$env:OPENAI_BASE_URL = "https://api.openai.com/v1"  # or your gateway
$env:OPENAI_API_KEY  = "..."
$env:OPENAI_MODEL    = "gpt-4.1-mini"             # example

uv run python main.py
```

`main.py` streams model output for each entry in `text_queries`.
Reasoning/thinking deltas (`ThinkingPartDelta`) are printed in a dim color.

起動時に、`eval()` を使った簡単なツール呼び出しテストも実行します。

It also fetches a random 600x600 image from https://picsum.photos (by following the redirect URL), prints the image URL, and asks the model what is in the image to test vision.
