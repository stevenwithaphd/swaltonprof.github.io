#!/usr/bin/env python3
"""
test_modelfile.py
Lab 5A Helper Script: Empirical Temperature & Syntax Verification
Compares tool-call formatting consistency between a low-temperature
Modelfile (secops-agent) and a high-temperature Modelfile (triage-creative).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

SKILL_REGEX = re.compile(r"```skill:([a-zA-Z0-9_]+)\((.*?)\)\s*```", re.DOTALL)

TEST_PROMPT = (
    "System alert: Drive C: is reporting low disk space. "
    "Invoke the disk audit skill for drive C:\\ first."
)


def resolve_ollama_chat_url(cli_url: str | None = None) -> str:
    """Resolve the Ollama /api/chat URL from --url, OLLAMA_HOST, or localhost default."""
    if cli_url:
        base = cli_url.rstrip("/")
        return base if base.endswith("/api/chat") else f"{base}/api/chat"
    env_host = os.environ.get("OLLAMA_HOST", "").strip()
    if env_host:
        if not env_host.startswith(("http://", "https://")):
            env_host = f"http://{env_host}"
        base = env_host.rstrip("/")
        return base if base.endswith("/api/chat") else f"{base}/api/chat"
    return "http://127.0.0.1:11434/api/chat"


def query_ollama(
    model_name: str,
    prompt: str,
    chat_url: str,
    allow_thinking: bool = False,
    think_supported: dict[str, bool] | None = None,
) -> tuple[str, str]:
    """
    Sends a single-turn chat request to the local Ollama daemon.
    Disables thinking by default (think=False) so reasoning models like gemma4
    do not collide with stop sequences mid-thought, automatically retrying
    without the think field for non-thinking models (e.g., qwen2.5-coder).
    Returns (content, thinking).
    """
    cache = think_supported if think_supported is not None else {}

    def _dispatch(include_think: bool) -> dict:
        body: dict = {
            "model": model_name,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
        }
        if include_think:
            body["think"] = allow_thinking
        payload = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            chat_url,
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))

    use_think_param = cache.get(model_name, True)
    try:
        data = _dispatch(include_think=use_think_param)
    except urllib.error.HTTPError as err:
        body = err.read().decode("utf-8", errors="replace")
        lowered = body.lower()
        if err.code == 400 and use_think_param and "think" in lowered and "not support" in lowered:
            cache[model_name] = False
            try:
                data = _dispatch(include_think=False)
            except urllib.error.HTTPError as retry_err:
                retry_body = retry_err.read().decode("utf-8", errors="replace")
                print(f"[ERROR] HTTP {retry_err.code} from Ollama for model '{model_name}': {retry_body}")
                sys.exit(1)
        else:
            print(f"[ERROR] HTTP {err.code} from Ollama for model '{model_name}': {body}")
            sys.exit(1)
    except urllib.error.URLError as err:
        print(f"[ERROR] Could not reach Ollama at {chat_url}: {err}")
        print("Ensure 'ollama serve' is running and your Modelfiles are compiled.")
        sys.exit(1)

    message = data.get("message", {}) if isinstance(data, dict) else {}
    content = str(message.get("content", "") or "").strip()
    thinking = str(message.get("thinking", "") or "").strip()
    return content, thinking


def evaluate_model(model_name: str, runs: int, chat_url: str, allow_thinking: bool = False) -> dict:
    """Runs the test prompt N times and checks regex compliance."""
    print("\n======================================================================")
    print(f" Testing Model: {model_name} ({runs} iterations)")
    print("======================================================================")

    valid_matches = 0
    hallucinated_obs = 0
    think_cache: dict[str, bool] = {}

    for i in range(1, runs + 1):
        response, thinking = query_ollama(
            model_name,
            TEST_PROMPT,
            chat_url=chat_url,
            allow_thinking=allow_thinking,
            think_supported=think_cache,
        )
        match = SKILL_REGEX.search(response)
        has_fake_obs = "observation:" in response.lower()

        if has_fake_obs:
            hallucinated_obs += 1

        if match:
            skill_name = match.group(1)
            skill_args = match.group(2)
            valid_matches += 1
            extra_chars = len(response) - len(match.group(0))
            chatter_note = f" (+{extra_chars} chars extra chatter)" if extra_chars > 0 else ""
            status = f"PASS -> ```skill:{skill_name}({skill_args})```{chatter_note}"
        elif not response and thinking:
            status = "FAIL (Empty content; model stopped inside thinking trace)"
        else:
            snippet = response.replace("\n", " ")[:60]
            status = f"FAIL (No valid skill fence) -> \"{snippet}...\""

        print(f" [Run {i}/{runs}] {status}", flush=True)

    return {
        "model": model_name,
        "runs": runs,
        "valid": valid_matches,
        "fake_obs": hallucinated_obs,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark tool-call syntax reliability across Ollama Modelfiles."
    )
    parser.add_argument(
        "--models",
        nargs="+",
        default=["secops-agent"],
        help="One or more compiled Ollama model names to test (e.g., secops-agent triage-creative).",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=5,
        help="Number of test iterations per model (default: 5; must be >= 1).",
    )
    parser.add_argument(
        "--url",
        default=None,
        help="Ollama base URL or /api/chat endpoint (default: OLLAMA_HOST or http://127.0.0.1:11434/api/chat).",
    )
    parser.add_argument(
        "--think",
        action="store_true",
        help="Allow native model thinking traces instead of sending think=false for fast tool calls.",
    )
    args = parser.parse_args()

    if args.runs < 1:
        parser.error("--runs must be at least 1.")

    chat_url = resolve_ollama_chat_url(args.url)
    results = []
    for model in args.models:
        results.append(evaluate_model(model, args.runs, chat_url=chat_url, allow_thinking=args.think))

    print("\n======================================================================")
    print(" SUMMARY COMPARISON")
    print("======================================================================")
    print(f" {'Model Name':<22} | {'Valid Tool Syntax':<18} | {'Hallucinated Observations'}")
    print("-" * 70)
    for res in results:
        valid_str = f"{res['valid']} / {res['runs']}"
        obs_str = f"{res['fake_obs']} / {res['runs']}"
        print(f" {res['model']:<22} | {valid_str:<18} | {obs_str}")
    print("======================================================================\n")


if __name__ == "__main__":
    main()
