from __future__ import annotations

import asyncio
import contextlib
import io
import json
import os
import sys
import traceback
from collections.abc import Sequence
from urllib.request import Request, urlopen

from colorama import Fore, Style, just_fix_windows_console
from dotenv import load_dotenv
from pydantic_ai import Agent, ImageUrl, RunContext, UserContent
from pydantic_ai.messages import (
    PartDeltaEvent,
    PartStartEvent,
    TextPart,
    TextPartDelta,
    ThinkingPart,
    ThinkingPartDelta,
    ToolCallPart,
)
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

text_queries = [
    "あなたについて、軽く自己紹介してください。",
    "今後AIがいくら賢くなっても人間に追いつけない点は何だと思いますか？",
    "exp(-x^2)について、-infから+infまでの定積分を求めてください。",
]

# Agent eval test prompts – each should trigger the agent to call `run_python`
agent_eval_prompts = [
    "Pythonを使って、1から100までの合計を計算してください。",
    "Pythonで 'Hello, World!' を逆順にしてください。",
    "Pythonを使って、1000以下の素数の数を数えてください。",
    "Pythonで、リスト [3, 7, 2, 8, 1, 9, 4, 6, 5, 10] の平均値・中央値・最大値・最小値を求めてください。",
    "Pythonを使って、フィボナッチ数列の48~55項を表示してください。",
]


def _format_input_for_display(user_prompt: str | Sequence[UserContent]) -> str:
    if isinstance(user_prompt, str):
        return user_prompt

    return "\n".join(
        f"image_url={item.url}" if hasattr(item, "url") else f"text={item}"
        for item in user_prompt
    )


def _stream_to_console(
        *,
        agent: Agent,
        user_prompt: str | Sequence[UserContent],
        title: str,
        model_settings: dict[str, object],
) -> None:
    print(f"\n{Fore.CYAN}{title}{Style.RESET_ALL}")
    print(_format_input_for_display(user_prompt))
    print(f"{Fore.CYAN}--- Stream ---{Style.RESET_ALL}")

    async def _run() -> None:
        provider_details_by_thinking_index: dict[int, dict[str, object]] = {}
        raw_reasoning_text_by_thinking_index: dict[int, str] = {}

        def _write(text: str) -> None:
            sys.stdout.write(text)
            sys.stdout.flush()

        def _write_dim(text: str) -> None:
            _write(f"{Fore.LIGHTBLACK_EX}{text}{Style.RESET_ALL}")

        def _emit_raw_reasoning(index: int, raw_content: object) -> None:
            if not raw_content:
                return
            raw_text = "".join(raw_content)  # expected: list[str]
            prev = raw_reasoning_text_by_thinking_index.get(index, "")
            _write_dim(raw_text[len(prev):])
            raw_reasoning_text_by_thinking_index[index] = raw_text

        async for event in agent.run_stream_events(
                user_prompt, model_settings=model_settings
        ):
            match event:
                case PartStartEvent(part=TextPart(content=content)) if content:
                    _write(content)

                case PartStartEvent(
                    index=index,
                    part=ThinkingPart(content=content, provider_details=details),
                ):
                    if content:
                        _write_dim(content)
                    if details:
                        provider_details_by_thinking_index[index] = dict(details)
                        _emit_raw_reasoning(index, details.get("raw_content"))

                case PartDeltaEvent(delta=TextPartDelta(content_delta=content_delta)):
                    _write(content_delta)

                case PartDeltaEvent(
                    index=index,
                    delta=ThinkingPartDelta(
                        content_delta=content_delta, provider_details=details_delta
                    ),
                ):
                    if content_delta:
                        _write_dim(content_delta)

                    if not details_delta:
                        continue

                    existing_details = provider_details_by_thinking_index.get(index)
                    if callable(details_delta):
                        updated_details = details_delta(existing_details)
                    else:
                        updated_details = {**(existing_details or {}), **details_delta}

                    provider_details_by_thinking_index[index] = updated_details
                    _emit_raw_reasoning(index, updated_details.get("raw_content"))

                case PartStartEvent(part=ToolCallPart(tool_name=tool_name, args=args)):
                    args_str = (
                        json.dumps(args, ensure_ascii=False, indent=2)
                        if isinstance(args, dict)
                        else str(args)
                    )
                    _write(
                        f"\n{Fore.YELLOW}[Tool Call: {tool_name}]{Style.RESET_ALL}\n"
                    )
                    if args_str:
                        _write_dim(args_str + "\n")

    asyncio.run(_run())
    print("\n--- Done ---")


def _safe_eval_python(code: str) -> str:
    """Execute *code* in a restricted namespace and return combined output.

    Security note: this is intentionally **unsafe** – it is a test / demo
    tool.  Never expose this in production.
    """
    buf = io.StringIO()
    local_ns: dict[str, object] = {}

    try:
        with contextlib.redirect_stdout(buf):
            exec(
                compile(code, "<agent>", "exec"),
                {"__builtins__": __builtins__},
                local_ns,
            )
    except Exception:
        buf.write(traceback.format_exc())

    output = buf.getvalue()
    return output if output else "(no output)"


def main() -> None:
    # Entrypoint for running this repo as a script:
    #   uv run python main.py

    # Load .env into environment variables (if present)
    load_dotenv()

    # Environment mapping (will raise KeyError if missing)
    endpoint_url = os.environ["OPENAI_BASE_URL"]
    api_key = os.environ["OPENAI_API_KEY"]
    model_name = os.environ["OPENAI_MODEL"]

    # Optional model settings
    model_settings: dict[str, object] = {
        "extra_body": {
            "separate_reasoning": True,
            "chat_template_kwargs": {"enable_thinking": True},
        },
        "openai_reasoning_effort": "medium"
    }

    just_fix_windows_console()
    provider = OpenAIProvider(base_url=endpoint_url, api_key=api_key)
    model = OpenAIChatModel(model_name=model_name, provider=provider)
    agent = Agent(model)

    print("openai-api-tester: ready")
    print(f"endpoint_url={endpoint_url}")
    print(f"model={model_name}")
    print(f"model_settings={model_settings}")

    for q in text_queries:
        _stream_to_console(
            agent=agent,
            user_prompt=q,
            title="=== Query ===",
            model_settings=model_settings,
        )

    # Image understanding test
    for _ in range(3):
        url = f"https://picsum.photos/600"
        req = Request(url, headers={"User-Agent": "openai-api-tester"})
        with urlopen(req) as resp:
            image_url = resp.geturl()

        print(f"{Fore.CYAN}picsum_redirect_url={image_url}{Style.RESET_ALL}")

        user_prompt: list[UserContent] = [
            "この画像に何が写っているか、簡潔に説明してください。",
            ImageUrl(image_url),
        ]
        _stream_to_console(
            agent=agent,
            user_prompt=user_prompt,
            title="=== Image Test ===",
            model_settings=model_settings,
        )

    # ---- Agent with Python eval tool ----
    eval_agent = Agent(
        model,
        system_prompt=(
            "あなたはPythonコード実行アシスタントです。ユーザーの要求に応じて`run_python` ツールを使ってPythonコードを実行し、その結果を報告してください。"
        ),
    )

    @eval_agent.tool
    async def run_python(ctx: RunContext, code: str) -> str:  # noqa: ARG001
        """Execute Python code and return the output."""
        print(f"\n{Fore.GREEN}[run_python] args:{Style.RESET_ALL}")
        print(f"{Fore.LIGHTBLACK_EX}{code}{Style.RESET_ALL}")

        result = _safe_eval_python(code)

        print(f"{Fore.GREEN}[run_python] return:{Style.RESET_ALL}")
        print(f"{Fore.LIGHTBLACK_EX}{result}{Style.RESET_ALL}")
        return result

    for prompt in agent_eval_prompts:
        _stream_to_console(
            agent=eval_agent,
            user_prompt=prompt,
            title="=== Agent Eval ===",
            model_settings=model_settings,
        )


if __name__ == "__main__":
    main()
