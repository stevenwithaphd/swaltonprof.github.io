"""
local_api_test.py
Automated latency and throughput benchmarking tool for local OpenAI-compatible endpoints.
Compatible with both Ollama (port 11434) and LM Studio (port 1234).
"""

import argparse
import sys
import time

try:
    from openai import OpenAI
except ImportError:
    print("[ERROR] Missing required library 'openai'. Install via: pip install openai")
    sys.exit(1)


def run_benchmark(base_url: str, model_name: str, stream: bool = False):
    print("\n=======================================================")
    print(f" TARGET ENDPOINT : {base_url}")
    print(f" TARGET MODEL    : {model_name}")
    print(f" STREAMING MODE  : {stream}")
    print("=======================================================\n")

    client = OpenAI(base_url=base_url, api_key="local-tinkerer")

    prompt = (
        "Explain the mechanical difference between an automotive supercharger "
        "and a turbocharger, focusing on where each draws its driving energy."
    )

    print(f"[*] Dispatching test prompt: '{prompt}'\n")

    try:
        if not stream:
            # Non-streaming benchmark
            start_time = time.perf_counter()
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": "You are a concise Mechanical Engineer."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1024
            )
            total_time = time.perf_counter() - start_time

            choices = getattr(response, "choices", None)
            message = choices[0].message if choices else None
            raw_content = getattr(message, "content", None) if message else None
            reply = raw_content if isinstance(raw_content, str) else ""
            rc = getattr(message, "reasoning_content", None) if message else None
            r = getattr(message, "reasoning", None) if message else None
            reasoning = (rc if isinstance(rc, str) and rc.strip() else "") or (r if isinstance(r, str) and r.strip() else "")
            usage = getattr(response, "usage", None)
            raw_tokens = getattr(usage, "completion_tokens", None) if usage else None
            if isinstance(raw_tokens, int) and not isinstance(raw_tokens, bool) and raw_tokens >= 0:
                completion_tokens = raw_tokens
                tokens_label = f"{completion_tokens}"
                rate_label = "tokens/second (end-to-end, includes prefill/load overhead)"
            else:
                fallback_text = reply.strip() or reasoning.strip()
                completion_tokens = len(fallback_text.split())
                tokens_label = f"{completion_tokens} (estimated words; server omitted completion_tokens)"
                rate_label = "estimated words/second (end-to-end, includes prefill/load overhead)"

            if reasoning.strip() and not reply.strip():
                print("--- Thinking / Reasoning Trace (Model spent token budget in reasoning) ---")
                print(reasoning.strip())
                print("--------------------------------------------------------------------------\n")
            else:
                print("--- Response Content ---")
                print(reply.strip())
                print("------------------------\n")

            print(f"[+] Total Duration         : {total_time:.2f} seconds (end-to-end, includes prefill/load overhead)")
            print(f"[+] Completion Tokens      : {tokens_label}")
            if total_time <= 0:
                print("[+] Generation Throughput  : N/A (elapsed duration was 0s)")
            elif total_time < 0.001:
                print(f"[+] Generation Throughput  : N/A (elapsed duration too short: {total_time * 1000:.3f} ms)")
            else:
                tok_sec = completion_tokens / total_time
                print(f"[+] Generation Throughput  : {tok_sec:.2f} {rate_label}")

        else:
            # Streaming benchmark (Measures Time to First Token)
            start_time = time.perf_counter()
            first_token_time = None
            last_token_time = None
            token_count = 0
            current_section = None

            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": "You are a concise Mechanical Engineer."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=1024,
                stream=True
            )

            print("--- Live Streaming Output ---")
            for chunk in response:
                choices = getattr(chunk, "choices", None)
                delta_obj = choices[0].delta if choices else None
                raw_content_delta = getattr(delta_obj, "content", None) if delta_obj else None
                content_delta = raw_content_delta if isinstance(raw_content_delta, str) and raw_content_delta else None
                rc = getattr(delta_obj, "reasoning_content", None) if delta_obj else None
                r = getattr(delta_obj, "reasoning", None) if delta_obj else None
                if isinstance(rc, str) and rc.strip():
                    reasoning_delta = rc
                elif isinstance(r, str) and r.strip():
                    reasoning_delta = r
                else:
                    reasoning_delta = rc if isinstance(rc, str) and rc else (r if isinstance(r, str) and r else None)

                if not content_delta and not reasoning_delta:
                    continue

                chunk_time = time.perf_counter()
                if first_token_time is None:
                    first_token_time = chunk_time
                last_token_time = chunk_time
                token_count += 1

                if reasoning_delta:
                    if current_section is None:
                        sys.stdout.write("--- Thinking / Reasoning Trace ---\n")
                    elif current_section != "reasoning":
                        sys.stdout.write("\n\n--- Thinking / Reasoning Trace ---\n")
                    current_section = "reasoning"
                    sys.stdout.write(reasoning_delta)

                if content_delta:
                    if current_section == "reasoning":
                        sys.stdout.write("\n\n--- Response Content ---\n")
                    current_section = "content"
                    sys.stdout.write(content_delta)

                sys.stdout.flush()
            print("\n-----------------------------\n")

            total_stream_time = time.perf_counter() - start_time
            decode_time = (last_token_time - first_token_time) if (first_token_time is not None and last_token_time is not None) else 0.0

            if first_token_time is None:
                print("[+] Time to First Token (TTFT) : N/A (no content or reasoning chunks received)")
            else:
                ttft = first_token_time - start_time
                print(f"[+] Time to First Token (TTFT) : {ttft:.3f} seconds (Prefill Latency)")
            print(f"[+] Total Streaming Duration   : {total_stream_time:.2f} seconds (end-to-end)")
            print(f"[+] Active Decode Duration     : {decode_time:.2f} seconds")
            print(f"[+] Chunks Received            : {token_count}")
            if token_count < 2:
                print("[+] Streaming Throughput       : N/A (need at least 2 chunks to measure decode rate)")
            elif decode_time < 0.001:
                print(f"[+] Streaming Throughput       : N/A (decode interval too short: {decode_time * 1000:.3f} ms)")
            else:
                tok_sec = (token_count - 1) / decode_time
                print(f"[+] Streaming Throughput       : {tok_sec:.2f} chunks/second")

    except Exception as exc:
        print(f"\n[FAIL] Error communicating with endpoint {base_url}: {exc}")
        print("[TIP] Ensure the server is actively listening and the model name matches an installed model.")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="Benchmark local OpenAI-compatible inference endpoints.")
    parser.add_argument(
        "--endpoint",
        default="http://localhost:11434/v1",
        help="Base URL of the local REST server (default: http://localhost:11434/v1 for Ollama, http://localhost:1234/v1 for LM Studio)"
    )
    parser.add_argument(
        "--model",
        default="gemma4:e4b",
        help="Model tag or identifier to test (default: gemma4:e4b)"
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="Enable streaming mode to measure Time to First Token (TTFT)"
    )
    args = parser.parse_args()

    run_benchmark(base_url=args.endpoint, model_name=args.model, stream=args.stream)


if __name__ == "__main__":
    main()
