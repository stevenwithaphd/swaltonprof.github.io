"""
test_lmstudio.py
Verifies connectivity and chat completions against a local LM Studio REST server.
Compatible with the standard openai-python SDK and LM Studio 0.4+ JIT loading.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request

try:
    from openai import OpenAI
except ImportError:
    print("[ERROR] The openai library is required. Install via: pip install openai")
    sys.exit(1)


def is_embedding_model(model_id: str, model_type: str | None = None) -> bool:
    """Return True if a model appears to be an embedding model rather than an LLM."""
    if model_type and "embed" in model_type.lower():
        return True
    return "embed" in model_id.lower()


def fetch_loaded_llm_from_v0(base_url: str, timeout: float = 3.0) -> str | None:
    """
    Query LM Studio's native /api/v0/models endpoint to find an actively loaded LLM.
    Avoids accidentally picking an embedding model or JIT-loading a huge un-loaded
    model from /v1/models under LM Studio 0.4+.
    """
    parsed = urllib.parse.urlsplit(base_url.rstrip("/"))
    path = parsed.path.rstrip("/")
    if path.endswith("/v1"):
        path = path[:-3]
    v0_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, f"{path}/api/v0/models", "", ""))

    try:
        req = urllib.request.Request(v0_url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None

    items = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        return None

    for item in items:
        if not isinstance(item, dict):
            continue
        model_id = item.get("id")
        state = str(item.get("state", "")).lower()
        model_type = str(item.get("type", ""))
        if isinstance(model_id, str) and model_id.strip() and state == "loaded":
            if not is_embedding_model(model_id, model_type):
                return model_id.strip()
    return None


def discover_target_model(base_url: str, client: OpenAI, explicit_model: str | None = None) -> str | None:
    """Select an explicit model, an actively loaded LLM, or a safe /v1/models fallback."""
    if explicit_model and explicit_model.strip():
        return explicit_model.strip()

    loaded_id = fetch_loaded_llm_from_v0(base_url)
    if loaded_id:
        print(f"[+] Detected actively loaded LLM via /api/v0/models: {loaded_id}")
        return loaded_id

    models = client.models.list()
    raw_ids = [m.id for m in (models.data or []) if isinstance(getattr(m, "id", None), str) and m.id.strip()]
    llm_ids = [mid for mid in raw_ids if not is_embedding_model(mid)]

    if not llm_ids:
        return None

    if len(llm_ids) > 1:
        print(f"[*] Multiple models reported by /v1/models (JIT catalog): {', '.join(llm_ids[:5])}")
        print("[*] Tip: pass --model <model-id> to pin a specific model explicitly.")
    return llm_ids[0]


def main():
    parser = argparse.ArgumentParser(description="Verify connectivity to a local LM Studio REST server.")
    parser.add_argument(
        "--endpoint",
        default="http://127.0.0.1:1234/v1",
        help="Base URL of the local LM Studio REST server (default: http://127.0.0.1:1234/v1)"
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Explicit model ID to query (recommended under LM Studio 0.4+ JIT mode, e.g. google/gemma-4-e4b)"
    )
    args = parser.parse_args()

    # Local servers do not enforce API keys, but the SDK requires a non-empty string
    api_key = "lm-studio"

    print(f"[*] Initializing connection to local LM Studio endpoint: {args.endpoint}")
    client = OpenAI(base_url=args.endpoint, api_key=api_key)

    try:
        # Step 1: Resolve active or explicitly requested LLM
        print("[*] Resolving target LLM...")
        active_model = discover_target_model(args.endpoint, client, args.model)
        if not active_model:
            print("[WARN] No chat LLM found in LM Studio (only empty or embedding entries detected).")
            print("[TIP] Load a chat model in LM Studio or pass --model <model-id>.")
            sys.exit(1)

        print(f"[+] Connected successfully! Target model: {active_model}")

        # Step 2: Execute test chat completion
        prompt = "Explain in two sentences why memory bandwidth governs LLM generation speed."
        print(f"[*] Sending prompt: '{prompt}'")

        start_time = time.perf_counter()
        response = client.chat.completions.create(
            model=active_model,
            messages=[
                {"role": "system", "content": "You are an expert systems engineer."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2,
            max_tokens=1024
        )
        elapsed = time.perf_counter() - start_time

        choices = getattr(response, "choices", None)
        message = choices[0].message if choices else None
        raw_content = getattr(message, "content", None) if message else None
        reply = raw_content if isinstance(raw_content, str) else ""
        rc = getattr(message, "reasoning_content", None) if message else None
        r = getattr(message, "reasoning", None) if message else None
        reasoning = (rc if isinstance(rc, str) and rc.strip() else "") or (r if isinstance(r, str) and r.strip() else "")
        usage = getattr(response, "usage", None)
        raw_tokens = getattr(usage, "completion_tokens", None) if usage else None
        tokens = raw_tokens if isinstance(raw_tokens, int) and not isinstance(raw_tokens, bool) and raw_tokens >= 0 else None

        if reasoning.strip() and not reply.strip():
            print("\n=== Reasoning Trace Only (Final content was empty) ===")
            print(reasoning.strip())
        else:
            print("\n=== Model Response ===")
            print(reply.strip())
        print("======================\n")
        print(f"[+] Total round-trip latency: {elapsed:.2f}s (includes prefill/load overhead)")
        if tokens is None:
            print("[+] Completion token count unavailable from server usage payload.")
        elif tokens > 0 and elapsed >= 0.001:
            print(f"[+] Generated {tokens} tokens (~{tokens / elapsed:.1f} tokens/sec end-to-end, includes prefill/load overhead)")
        elif tokens > 0:
            print(f"[+] Generated {tokens} tokens (elapsed duration too short for reliable rate: {elapsed * 1000:.3f} ms)")
        else:
            print(f"[+] Generated {tokens} tokens")

    except Exception as exc:
        print(f"\n[FAIL] Failed to communicate with LM Studio: {exc}")
        print("[TIP] Ensure LM Studio is open, a model is loaded, and the local server is started on port 1234.")
        sys.exit(1)


if __name__ == "__main__":
    main()
