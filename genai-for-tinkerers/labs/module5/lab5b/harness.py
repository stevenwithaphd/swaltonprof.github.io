#!/usr/bin/env python3
"""
harness.py
Lab 5B: Vibe-Coded Basic Polyglot Agent Harness with 2-Tier HITL Safety Gate
Demonstrates the four core touch points of an autonomous local agent:
  1. Tool Registry & Risk Tier Classification (Tier 1 Safe vs. Tier 2 HITL)
  2. Polyglot Subprocess Runners (Python & PowerShell with shell=False)
  3. The 2-Tier HITL Emergency Brake (Fail-Closed on EOF/Interrupt)
  4. The Dispatcher Loop & Observation Feedback Pipe (Ollama /api/chat)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

DEFAULT_MODEL = "secops-agent"
MAX_TURNS = 5

# -----------------------------------------------------------------------------
# TOUCH POINT 1: Tool Registry & Risk Tier Classification
# Tier 1 = Safe / Read-Only Telemetry (Auto-executed by the harness)
# Tier 2 = Modifying / High-Risk (Stops at the Human-in-the-Loop Emergency Brake)
# -----------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TOOL_REGISTRY = {
    "disk_audit_skill": {
        "runner": "python",
        "path": os.path.join(BASE_DIR, "disk_audit_skill.py"),
        "tier": 1,
        "description": "Audits drive capacity and free space (Read-Only).",
    },
    "defender_check_skill": {
        "runner": "powershell",
        "path": os.path.join(BASE_DIR, "defender_check_skill.ps1"),
        "tier": 1,
        "description": "Checks Windows Defender status and signature age (Read-Only).",
    },
    "isolate_host": {
        "runner": "powershell",
        "path": os.path.join(BASE_DIR, "isolate_host.ps1"),
        "tier": 2,
        "named_param": "-Reason",
        "description": "Simulates host network containment (Requires HITL Approval).",
    },
    "exec_cmd": {
        "runner": "shell",
        "path": None,
        "tier": 2,
        "description": "Executes a raw operating system command (Requires HITL Approval).",
    },
}

# Matches code-fenced skill invocations: ```skill:skill_name(arg="val")```
SKILL_REGEX = re.compile(r"```skill:([a-zA-Z0-9_]+)\((.*?)\)\s*```", re.DOTALL)


def resolve_ollama_chat_url(cli_url: str | None = None) -> str:
    """Resolve Ollama's /api/chat URL from --url, OLLAMA_HOST, or localhost default."""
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


# -----------------------------------------------------------------------------
# TOUCH POINT 2: Polyglot Subprocess Runners (The Drivetrain)
# Always pass discrete argument lists with shell=False and explicit timeouts.
# -----------------------------------------------------------------------------
def _unescape_arg(value: str, quote_char: str) -> str:
    """Unescapes doubled backslashes and escaped quotes matching quote_char."""
    out = value.replace(f"\\{quote_char}", quote_char)
    return out.replace("\\\\", "\\")


def parse_skill_args(raw_args: str) -> list[str]:
    """Extracts quoted values from key="value" pairs into a clean list."""
    if not raw_args.strip():
        return []
    expected_kv = len(re.findall(r'(?:^|,)\s*\w+\s*=\s*["\']', raw_args))
    kv_matches = list(re.finditer(r'\w+\s*=\s*(?:"((?:\\.|[^"\\])*)"|\'((?:\\.|[^\'\\])*)\')', raw_args))
    if kv_matches and len(kv_matches) >= expected_kv:
        return [
            _unescape_arg(m.group(1), '"') if m.group(1) is not None else _unescape_arg(m.group(2), "'")
            for m in kv_matches
        ]
    # Fallback for unescaped trailing backslashes on Windows paths (e.g. drive="C:\")
    fb_kv = list(re.finditer(r'\w+\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', raw_args))
    if fb_kv:
        return [m.group(1) if m.group(1) is not None else m.group(2) for m in fb_kv]
    q_matches = list(re.finditer(r'(?:"((?:\\.|[^"\\])*)"|\'((?:\\.|[^\'\\])*)\')', raw_args))
    if q_matches:
        return [
            _unescape_arg(m.group(1), '"') if m.group(1) is not None else _unescape_arg(m.group(2), "'")
            for m in q_matches
        ]
    # Fallback for unquoted key=value (e.g., drive=C:\) emitted by smaller local models
    unquoted_kv = re.match(r"^\w+\s*=\s*(.+)$", raw_args.strip())
    if unquoted_kv:
        return [unquoted_kv.group(1).strip()]
    return [raw_args.strip()]


def run_python_skill(script_path: str, args: list[str]) -> str:
    """Runs a registered Python skill in an isolated child process."""
    cmd = [sys.executable, script_path] + args
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=15, check=False)
        return proc.stdout.strip() if proc.returncode == 0 else f"[ERROR] {proc.stderr.strip()}"
    except subprocess.TimeoutExpired:
        return "[ERROR] Python skill timed out after 15 seconds."
    except Exception as exc:
        return f"[ERROR] Failed to run Python skill: {exc}"


def run_powershell_skill(script_path: str, args: list[str], named_param: str | None = None) -> str:
    """Runs a registered PowerShell skill with non-interactive flags."""
    ps_bin = shutil.which("powershell.exe") or shutil.which("pwsh")
    if not ps_bin:
        return "[SIMULATED PS OUTPUT] PowerShell binary not found on this OS."
    ps_args = [named_param, args[0]] if (named_param and args) else args
    cmd = [ps_bin, "-NoProfile", "-NonInteractive"]
    if os.name == "nt":
        # ExecutionPolicy is Windows-only; passing it to pwsh on Linux/macOS causes an error.
        cmd.extend(["-ExecutionPolicy", "Bypass"])
    cmd.extend(["-File", script_path])
    cmd.extend(ps_args)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20, check=False)
        return proc.stdout.strip() if proc.returncode == 0 else f"[ERROR] {proc.stderr.strip()}"
    except subprocess.TimeoutExpired:
        return "[ERROR] PowerShell skill timed out after 20 seconds."
    except Exception as exc:
        return f"[ERROR] Failed to run PowerShell skill: {exc}"


# -----------------------------------------------------------------------------
# TOUCH POINT 3: The 2-Tier HITL Emergency Brake (Fail-Closed)
# -----------------------------------------------------------------------------
def hitl_emergency_brake(tool_name: str, raw_args: str, description: str) -> bool:
    """Halts execution and requires explicit human Operator confirmation for Tier 2 tools."""
    print("\n" + "!" * 70)
    print(" [!] HITL EMERGENCY BRAKE ENGAGED: TIER 2 ACTION INTERCEPTED")
    print("!" * 70)
    print(f" Proposed Tool:  {tool_name}")
    print(f" Raw Arguments:  {raw_args or '(none)'}")
    print(f" Tool Purpose:   {description}")
    print("-" * 70)

    while True:
        try:
            choice = input(" Authorize this execution on the host? [Y/N]: ").strip().upper()
        except (EOFError, KeyboardInterrupt):
            print("\n [ABORTED] Non-interactive EOF or interrupt received. Failing closed (denied).")
            return False
        if choice in ("Y", "YES"):
            print(" [APPROVED] Operator authorized execution.")
            return True
        if choice in ("N", "NO"):
            print(" [ABORTED] Operator denied execution. Returning abort observation.")
            return False
        print(" Please enter 'Y' to approve or 'N' to deny.")


# -----------------------------------------------------------------------------
# TOUCH POINT 4: The Dispatcher Loop & Observation Feedback Pipe
# -----------------------------------------------------------------------------
def query_ollama_chat(
    model_name: str,
    messages: list[dict],
    chat_url: str,
    allow_thinking: bool = False,
    think_supported: dict[str, bool] | None = None,
) -> str:
    """
    Sends the conversation history to Ollama's /api/chat endpoint.
    Disables thinking by default (think=False) for fast, deterministic tool calls
    on reasoning models (e.g., gemma4, qwen3.8), and automatically retries without
    the think parameter if the model does not support thinking (e.g., qwen2.5-coder).
    """
    cache = think_supported if think_supported is not None else {}

    def _dispatch(include_think: bool) -> dict:
        body: dict = {
            "model": model_name,
            "messages": messages,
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
        with urllib.request.urlopen(req, timeout=90) as resp:
            return json.loads(resp.read().decode("utf-8"))

    use_think_param = cache.get(model_name, True)
    try:
        data = _dispatch(include_think=use_think_param)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        lowered = body.lower()
        if exc.code == 400 and use_think_param and "think" in lowered and "not support" in lowered:
            cache[model_name] = False
            try:
                data = _dispatch(include_think=False)
            except urllib.error.HTTPError as retry_exc:
                retry_body = retry_exc.read().decode("utf-8", errors="replace")
                print(f"[FATAL] HTTP {retry_exc.code} from Ollama for model '{model_name}': {retry_body}")
                sys.exit(1)
        else:
            print(f"[FATAL] HTTP {exc.code} from Ollama for model '{model_name}': {body}")
            sys.exit(1)
    except urllib.error.URLError as exc:
        print(f"[FATAL] Cannot connect to Ollama at {chat_url}: {exc}")
        sys.exit(1)

    message = data.get("message", {}) if isinstance(data, dict) else {}
    content = str(message.get("content", "") or "").strip()
    thinking = str(message.get("thinking", "") or "").strip()
    if not content and thinking:
        print("[WARN] Model returned empty content after thinking trace (stop token may have fired mid-thought).")
    return content


def run_agent_loop(
    user_prompt: str,
    model_name: str,
    chat_url: str | None = None,
    allow_thinking: bool = False,
):
    """Executes the multi-turn Reason -> Intercept -> Execute -> Observe loop."""
    target_url = chat_url or resolve_ollama_chat_url()
    print("=" * 70)
    print(f" HARNESS STARTED | Model: {model_name} | Endpoint: {target_url}")
    print(f" Mission Prompt:  {user_prompt}")
    print("=" * 70)

    messages = [{"role": "user", "content": user_prompt}]
    think_cache: dict[str, bool] = {}

    for turn in range(1, MAX_TURNS + 1):
        print(f"\n[Turn {turn}/{MAX_TURNS}] Waiting for model reasoning...")
        assistant_reply = query_ollama_chat(
            model_name,
            messages,
            chat_url=target_url,
            allow_thinking=allow_thinking,
            think_supported=think_cache,
        )
        print(f"\n--- Model Output ---\n{assistant_reply}\n--------------------")

        messages.append({"role": "assistant", "content": assistant_reply})

        # Inspect output for a tool invocation block
        match = SKILL_REGEX.search(assistant_reply)
        if not match:
            if not assistant_reply and turn >= 2:
                print("\n[COMPLETE] Output halted immediately (a stop sequence likely blocked a hallucinated Observation block).")
            else:
                print("\n[COMPLETE] Model finished synthesis with no further tool calls.")
            return

        tool_name = match.group(1).strip()
        raw_args = match.group(2).strip()
        parsed_args = parse_skill_args(raw_args)
        print(f"\n[INTERCEPT] Tool Call: {tool_name}({raw_args})")

        if tool_name not in TOOL_REGISTRY:
            obs = f"[ERROR] Unknown tool '{tool_name}'. Available tools: {list(TOOL_REGISTRY.keys())}"
        else:
            tool_meta = TOOL_REGISTRY[tool_name]
            if tool_meta["tier"] == 1:
                print(f"[TIER 1 SAFE] Auto-dispatching {tool_name}...")
                if tool_meta["runner"] == "python":
                    obs = run_python_skill(tool_meta["path"], parsed_args)
                else:
                    obs = run_powershell_skill(tool_meta["path"], parsed_args, tool_meta.get("named_param"))
            else:
                approved = hitl_emergency_brake(tool_name, raw_args, tool_meta["description"])
                if not approved:
                    obs = "[ABORT] Action denied by human Operator. Do not re-attempt this command."
                elif tool_meta["runner"] == "powershell":
                    obs = run_powershell_skill(tool_meta["path"], parsed_args, tool_meta.get("named_param"))
                else:
                    cmd_str = parsed_args[0] if parsed_args else raw_args
                    obs = f"[SIMULATED SHELL EXEC] Executed approved command: {cmd_str}"

        print(f"\n--- Observation Returned ---\n{obs}\n----------------------------")
        messages.append({"role": "user", "content": f"Observation:\n{obs}"})

    print("\n[WARNING] Reached MAX_TURNS limit. Stopping harness loop.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Basic Polyglot Agent Harness (Lab 5B)")
    parser.add_argument(
        "prompt",
        nargs="?",
        default="Audit the disk space on drive C:\\ and check Windows Defender status.",
        help="Mission prompt for the local agent.",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Compiled Ollama model name (default: {DEFAULT_MODEL}).",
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
    cli_args = parser.parse_args()
    run_agent_loop(
        cli_args.prompt,
        cli_args.model,
        chat_url=resolve_ollama_chat_url(cli_args.url),
        allow_thinking=cli_args.think,
    )
