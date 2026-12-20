---
layout: default
title: "Module 5: Custom Autonomous Agent Harnesses & Tool Runners"
date: 2026-12-20
description: "An engine on a wooden stand only makes noise; a transmission and a set of brakes put power to the pavement."
---

<div class="content-header">Module 5: Custom Autonomous Agent Harnesses & Tool Runners</div>

<div class="breadcrumbs">
  <a href="/">Home</a>
  <span class="separator">/</span>
  <a href="/genai-for-tinkerers/">GenAI for Tinkerers</a>
  <span class="separator">/</span>
  <span class="current">Module 5</span>
</div>

<div class="card" markdown="1">

# The Vehicle Metaphor: The Transmission, Pedals & Emergency Brake

In [Module 1](/genai-for-tinkerers/Module1.html) and [Module 4](/genai-for-tinkerers/Module4.html), we established that a Large Language Model is an untrusted crate motor. In [Lab 4B](/genai-for-tinkerers/labs/module4/lab4b/), we bolted that local motor into a permanent service bay by running [Ollama](https://ollama.com/) as a headless background daemon on port `11434`.

However, an engine sitting on a test stand cannot haul cargo across a muddy job site. If you feed fuel into an uncoupled motor and mash the throttle, the flywheel spins and the exhaust roars, but the wheels never turn. Even worse, if that motor suddenly surges without a brake lever within reach, you have no way to stop it before something breaks.

To turn a local model into a practical shop rig, we first tune the engine with an **Ollama Modelfile (The ECU Tune)** in Part A, and then wrap it in a basic Python script (`harness.py`) built around four mechanical touch points in Part B:

```text
+------------------------------------------------------------------------+
|         THE ENGINE TUNE + FOUR TOUCH POINTS OF HARNESS.PY              |
|                                                                        |
|   PART A: THE ECU TUNE (The Ollama Modelfile):                         |
|   * Bakes in system instructions, context limits (num_ctx), stop       |
|     sequences, and low temperature (0.0-0.2) for reliable syntax.      |
|                                                                        |
|   PART B: THE FOUR TOUCH POINTS INSIDE HARNESS.PY:                     |
|   TOUCH POINT 1: THE TOOL REGISTRY (TOOL_REGISTRY):                    |
|   * Explicit allowlist of approved tool names and Tier 1/2 risk labels.|
|   TOUCH POINT 2: THE DRIVETRAIN & LOW GEAR (Polyglot Tool Scripts):    |
|   * Small, deterministic Python scripts and PowerShell cmdlets that    |
|     check disk space or query Windows Defender where guessing fails.   |
|   TOUCH POINT 3: THE EMERGENCY BRAKE (2-Tier HITL Safety Gate):        |
|   * Tier 1 (Read-Only): Safe diagnostic checks run automatically.      |
|   * Tier 2 (Mutating): High-risk commands halt until you type [Y/N].   |
|   TOUCH POINT 4: THE PEDALS & SWITCHBOARD (The Dispatcher Loop):       |
|   * Compact Python while-loop that talks to Ollama, runs matched       |
|     tools, and feeds each Observation back for the next turn.          |
+------------------------------------------------------------------------+
```

* **The ECU Tune (Ollama Modelfile)**: Sets the engine's idle rules before it leaves the test stand, locking in low temperature, context length, stop sequences, and the exact tool tag format.
* **The Drivetrain & Low Gear (Deterministic Scripts)**: In our Master Vehicle Metaphor, a standard engine relies on low gear to multiply torque without stalling over steep terrain. An LLM is terrible at arithmetic, byte-to-gigabyte division, and knowing live operating system state. Rather than asking a probabilistic model to guess how much free space remains on `C:\`, the harness shifts into low range: it calls a 15-line Python or PowerShell script that queries the operating system directly and hands the exact numbers back to the model.
* **The Emergency Brake (Human-in-the-Loop Gate)**: Prevents runaway automation. If an agent decides that the fastest way to clear disk space is deleting a production directory or isolating a server's network card, the emergency brake locks the wheels. Execution pauses in the terminal until the human Operator inspects the exact command and approves or aborts it.
* **The Pedals (The Dispatcher Loop)**: Controls when the vehicle moves and when it stops. The loop passes the user's question to Ollama, checks whether the reply contains a tool request, executes the matching script, and pastes the output back into the conversation as an `Observation:`.

> [!NOTE]
> **Personal Reflection: Stripping the Mystery Out of "Autonomous Agents"**
> 
> If you listen to vendor keynotes or browse social media, you would think building an "Autonomous AI Agent" requires an army of PhD Computer Scientists and a sprawling web of complex frameworks. Vendors love to dress up basic orchestration in intimidating buzzwords so they can sell you an overpriced subscription.
> 
> Let us strip away the curtain right now: **an autonomous agent harness is just a `while` loop with a switchboard.**
> 
> Under the hood, every agent on the market follows the same simple rhythm:
> 1. Send a text prompt to the model.
> 2. Check the model's text reply to see if it asked to run a tool.
> 3. If it asked for a tool, run that local script and capture the text output.
> 4. Paste that output back into the chat history and let the model summarize the answer.
> 
> That is the entire secret. You do not need to memorize obscure socket libraries or write thousands of lines of plumbing by hand. Using the **vibe-coding** workflow we practiced in [Module 3](/genai-for-tinkerers/Module3.html), you can ask your AI pair-programmer to scaffold a clean, compact Python harness in two minutes. Your job as the Mechanic and Systems Architect is not typing boilerplate syntax; your job is understanding **the four touch points** so you can inspect the welds, plug in useful scripts, and test the brakes before putting the rig in gear.

* TOC
{:toc}

---

## Schedule & Semester Pacing: The Mid-Module Checkpoint

```text
+------------------------------------------------------------------------+
|                MODULE 5 SCHEDULE & MID-MODULE CHECKPOINT               |
|                                                                        |
|  [ PART A: ENGINE TUNING & TOOL SYNTAX ] (16-Wk: Wk 9 | 8-Wk: Sess 1)  |
|  * Section 1: How an Engine Asks for a Tool & Meet the Four Shop Tools |
|  * Section 2: Tuning the Engine with an Ollama Modelfile               |
|  * Section 3: Why Low Temperature & Stop Sequences Matter              |
|                                  |                                     |
|                                  v                                     |
|  [ MID-MODULE CHECKPOINT & DELIVERABLE ]                               |
|  * Homework / Lab 5A: Tuning the Engine (Modelfiles & Temperature)     |
|                                  |                                     |
|                                  v                                     |
|  [ PART B: THE VIBE-CODED HARNESS ]      (16-Wk: Wk 10 | 8-Wk: Sess 2) |
|  * Section 4: Walking the Four Touch Points of a Basic Harness         |
|  * Section 5: The Emergency Brake: 2-Tier HITL Safety Gates            |
|  * Lab 5B: Wiring the Drivetrain (Basic Polyglot Harness & HITL Gate)  |
+------------------------------------------------------------------------+
```

* **16-Week Schedule**: Complete Part A (Sections 1-3) and the **Lab 5A** Modelfile checkpoint during **Week 9**, then complete Part B (Sections 4-5) and **Lab 5B** during **Week 10**.
* **8-Week Schedule**: Cover Part A during the first session of **Week 5**, run the Lab 5A Modelfile test at the mid-week checkpoint, and wire up the vibe-coded harness in Part B and Lab 5B during the second session.

---

## Module Overview & Objectives

In [Module 4](/genai-for-tinkerers/Module4.html), we learned how to size open-weight models and talk to local REST endpoints (`http://localhost:11434/api/chat` and `/v1/chat/completions`). In this module, we take the model you already pulled in Module 4 and wrap it inside a clean, self-contained Python harness that can run local Python and PowerShell diagnostic scripts safely.

We will intentionally keep our harness compact and readable so that every moving part is visible. Once you see how this foundational loop operates, the remaining modules in the course will snap cleanly into place: adding persistent SQLite memory in Module 6, bolting on adversarial Prompt Guard filters in Module 7, and running a full capstone exercise in Module 8.

By the end of this module, Practitioners will be able to:

1. **Package Custom Agent Profiles with Ollama Modelfiles**: Compile reusable local model profiles (`ollama create`) with baked-in system instructions, context allocations (`num_ctx`), and stop tokens.
2. **Calibrate Temperature and Stop Sequences for Tool Reliability**: Explain why low sampling temperature (`0.0-0.2`) and explicit stop sequences (`Observation:`) prevent broken tool syntax and hallucinated command outputs.
3. **Demystify Agent Tool-Calling Mechanics**: Contrast transparent code-fenced tool tags with native JSON `tools` arrays inside the Reason and Act (ReAct) loop.
4. **Vibe-Code and Audit a Polyglot Tool Harness**: Guide an AI pair-programmer to scaffold a basic Python dispatcher loop, inspecting the touch points where Python (`subprocess.run`) and Windows PowerShell scripts execute.
5. **Enforce a 2-Tier Human-in-the-Loop (HITL) Safety Gate**: Separate automatic read-only telemetry checks (Tier 1) from state-changing actions (Tier 2) that halt for explicit human Operator approval.

---

> [!CAUTION]
> **Quarantined Lab Safety: Test Harnesses in a Sandbox**
> 
> Whenever you wire an LLM to a script that can launch subprocesses on an operating system, you must respect the blast radius. Even a well-intentioned local model can misinterpret a prompt or stumble over a malformed file path.
> 
> Run the exercises in this module inside an isolated virtual machine (Windows Sandbox, Hyper-V, VirtualBox, or Proxmox) or a non-privileged test environment. Never run an experimental agent harness from an elevated Domain Admin or `root` shell on a production machine.

---

## 1. How an Engine Asks for a Tool (And Meet the Four Shop Tools)

How does a text-only neural network "call a tool"? The short answer is: **it doesn't.**

This interleaving of verbal reasoning traces with external action calls was formalized in [Shunyu Yao and colleagues' ReAct (Reason + Act) research](https://arxiv.org/abs/2210.03629) and expanded in [Meta AI's Toolformer study](https://arxiv.org/abs/2302.04761). An LLM never opens a PowerShell console or executes a Python function itself. It only outputs text. Your harness script watches that text for a specific pattern, pauses the conversation, runs the requested script on the host, and feeds the result back into the next turn.

In practice, there are two ways harnesses format that handshake:

| Approach | What the Model Emits | Pros & Trade-Offs for the Tinkerer |
|---|---|---|
| **1. Code-Fenced Skill Tags**<br/>*(Used in Lab 5A & Lab 5B)* | ```` ```skill:disk_audit_skill(drive="C:\\")``` ```` | **100% Transparent & Universal**: Easy to read in terminal logs, intercepted by a single 1-line Python regex, and works on *every* local model (even tiny 2B models that lack native tool-calling templates). |
| **2. Native JSON `tools` API**<br/>*([Ollama Tool Support](https://ollama.com/blog/tool-support) / OpenAI Spec)* | Structured JSON `tool_calls` array inside the HTTP response object. | **Production API Standard**: Supported by modern families like `gemma4`, `qwen3.8`, `qwen2.5-coder`, and `llama3.1+`. The client sends a JSON schema array in the request, and Ollama parses the model's output into structured JSON arguments automatically. |

In this module, we build our basic harness using **Code-Fenced Skill Tags** first. Why? Because when you are learning how an agent harness works, nothing beats seeing the exact tool tag printed right in your terminal output and watching a single regular expression (`SKILL_REGEX`) catch it in plain sight. Once you understand that loop, switching to native JSON `tool_calls` is just swapping a regex match for a JSON dictionary lookup.

### Meet the Four Shop Tools

Before we configure a single line in our Modelfile, here are the four tools our Module 5 endpoint triage rig knows about:

| Tool Name | Runs Via | Risk Tier | What It Does |
|---|---|---|---|
| `disk_audit_skill` | Python, [`disk_audit_skill.py`](/genai-for-tinkerers/labs/module5/lab5b/disk_audit_skill.py) | Tier 1 (Auto) | Checks total, used, and free disk space via `shutil.disk_usage()`. |
| `defender_check_skill` | PowerShell, [`defender_check_skill.ps1`](/genai-for-tinkerers/labs/module5/lab5b/defender_check_skill.ps1) | Tier 1 (Auto) | Queries Windows Defender status and signature age (with sandbox fallback). |
| `isolate_host` | PowerShell, [`isolate_host.ps1`](/genai-for-tinkerers/labs/module5/lab5b/isolate_host.ps1) | Tier 2 (HITL) | Simulated host network containment script (halted for `[Y/N]` approval). |
| `exec_cmd` | Built-in simulated shell handler in [`harness.py`](/genai-for-tinkerers/labs/module5/lab5b/harness.py) | Tier 2 (HITL) | Simulates a raw OS command (halted for `[Y/N]` approval; never touches your live shell). |

In **Lab 5A**, none of these scripts execute yet: we only teach the model their names and exact tag format on the test stand. In **Lab 5B**, `harness.py` catches those tags and runs the actual scripts.

---

## 2. Tuning the Engine with an Ollama Modelfile (The ECU Tune)

In [Lab 4B](/genai-for-tinkerers/labs/module4/lab4b/), you pulled a base open-weight model and queried it over HTTP. For a smooth, single-track walkthrough, Module 5 standardizes on the **Gemma 4** family (`gemma4:e4b` by default, scaling cleanly across `e2b`, `12b`, `26b`, and `31b`), though any compatible Ollama tag can be swapped onto the `FROM` line later. Out of the box, a base instruct model is tuned to be a helpful, chatty generalist. It does not know what scripts exist in your folder, how you want tool requests formatted, or when to stop talking and wait for script output.

You *could* paste a 30-line block of rules into the JSON payload of every single API call, along with custom temperature and context settings. However, a cleaner approach is baking those rules directly into a dedicated profile using an **[Ollama Modelfile](https://docs.ollama.com/modelfile)**.

Think of a `Modelfile` like a `Dockerfile` for local AI, or a saved ECU profile in your vehicle: it does not duplicate the multi-gigabyte model weights on your hard drive. Instead, it creates a lightweight wrapper pointing to your existing base weights while locking in your custom system prompt and runtime parameters. Unlike the LoRA weight adapters we discussed in Module 1, a Modelfile leaves the base weights untouched and adjusts only the prompt, temperature, context window, and stop sequences.

```dockerfile
# ==============================================================================
# Modelfile: secops-agent (Deterministic Endpoint Triage Tune)
# ==============================================================================
# 1. Base Weights (Use any model already in your 'ollama list' from Module 4)
FROM gemma4:e4b

# 2. Runtime Hyperparameters
PARAMETER temperature 0.1
PARAMETER top_p 0.9
PARAMETER num_ctx 16384

# 3. Stop Sequences (Crucial: stops the model from faking its own Observation!)
# Include <turn|> for Gemma 4, plus common EOS tokens for Qwen, Gemma 2/3, and Llama 3.x
PARAMETER stop "Observation:"
PARAMETER stop "<turn|>"
PARAMETER stop "<|im_end|>"
PARAMETER stop "<end_of_turn>"
PARAMETER stop "<|eot_id|>"

# 4. System Persona & Tool Contract
SYSTEM """You are a local SecOps diagnostic assistant operating inside a Python tool harness.
You do not have direct access to the operating system. To inspect the system or take action, you must emit a single tool call inside a markdown code fence on one line using this exact format (NEVER use ```tool_code):

Format: ```skill:skill_name(arg="value")```

Registered Skills in the Harness (always use the ```skill: prefix):
1. ```skill:disk_audit_skill(drive="C:\\")```: [Tier 1 Safe Read-Only] Checks total, used, and free disk space on the target drive.
2. ```skill:defender_check_skill()```: [Tier 1 Safe Read-Only] Checks Windows Defender real-time protection and signature age.
3. ```skill:isolate_host(reason="...")```: [Tier 2 High-Risk Mutating] Isolates the host network adapter (requires human approval).
4. ```skill:exec_cmd(command="...")```: [Tier 2 High-Risk Mutating] Runs a shell command on the host (requires human approval).

Operational Rules:
- Emit only ONE tool call at a time and wait for the harness to return an Observation.
- Always wrap every tool call in triple backticks starting with ```skill: (never ```tool_code).
- Never invent or guess tool output; wait for the Observation block.
- If the human Operator denies a Tier 2 action ([ABORT]), acknowledge the denial and do not re-attempt the command.
- Once all needed observations are gathered, provide a concise plain-English summary for the Operator without starting with the word Observation and without emitting further skill blocks."""
```

### The Five Directives Every Tinkerer Needs to Know

As documented in the [official Ollama Modelfile reference](https://docs.ollama.com/modelfile), a production agent tune relies on five core settings:

| Directive | What It Controls | Why It Matters for an Agent Harness |
|---|---|---|
| **`FROM`** | Base model weights (default `gemma4:e4b`, or any other `gemma4` size or local tag in your `ollama list`). | Shares the underlying GGUF layers you already downloaded in Module 4; compiling a new Modelfile reuses those existing layers without re-downloading or duplicating multi-gigabyte weights (so it finishes quickly once the base model is already in `ollama list`). |
| **`SYSTEM`** | The permanent system instruction prefix. | Defines the agent's role, lists the exact tools registered in your Python harness, and demonstrates the required output format. |
| **`PARAMETER temperature`** | Token sampling randomness (`0.0` to `2.0`). | Locking temperature to `0.1` keeps tool names, parentheses, and quotes consistent across runs. |
| **`PARAMETER num_ctx`** | Context window buffer size (in tokens). | Explicitly locks the working context window (e.g., `16384` tokens) instead of relying on Ollama's VRAM-tiered defaults (`4,096` below 24 GiB VRAM, `32,768` at 24-48 GiB, `262,144` at 48 GiB+), ensuring multi-turn command observations do not silently overflow on smaller cards or over-allocate KV cache on larger ones. |
| **`PARAMETER stop`** | Halting strings (`"Observation:"`). | Forces the engine to stop generating the instant it finishes requesting a tool, handing control back to your Python script. |

Compiling and testing your custom profile from the terminal takes two commands:

```bash
# Compile the Modelfile into a local profile named 'secops-agent'
ollama create secops-agent -f ./sample_modelfile.txt

# Verify the compiled instructions and parameters
ollama show secops-agent --modelfile
```

---

## 3. Why Low Temperature and Stop Sequences Matter

When you first wire a local model to a Python script, two classic hiccups catch almost every newcomer off guard: **broken tool syntax** and **hallucinated observations**. Both are solved right inside the Modelfile before writing a single line of Python.

### Problem 1: Broken Tool Syntax (Solved by Low Temperature)

As we explored in [Module 1](/genai-for-tinkerers/Module1.html), an LLM predicts the next token by assigning probability scores across its vocabulary. The **temperature** parameter controls how adventurous the model is when picking from those probabilities:

* **High Temperature (`0.8` to `1.0`, Brainstorming Mode)**: Lets lower-probability tokens win for conversational variety. Great for prose, bad for parsers: the model is more likely to add chatty filler, swap quotes or argument names (`path=` instead of `drive=`), or paraphrase the tool name instead of emitting the exact tag your regex expects.
* **Low Temperature (`0.0` to `0.2`, Harness Mode)**: Keeps sampling pinned to the highest-probability tokens every run. Your parser sees consistent tool names, parentheses, quotes, and strict JSON conforming to [RFC 8259](https://datatracker.ietf.org/doc/html/rfc8259) instead of creative improvisation.

### Problem 2: Playing Both Sides of the Chessboard (Solved by Stop Sequences)

Open-weight models have seen thousands of troubleshooting transcripts during training. If you ask an unconfigured model to run a disk check, it will frequently output the tool call and then *keep right on typing*, inventing a fake `Observation:` block and summarizing imaginary disk numbers before your Python script has even started!

By adding `PARAMETER stop "Observation:"` to your Modelfile, the inference server monitors the outgoing token stream. The millisecond the model tries to type the word `Observation:`, Ollama cuts the microphone and returns the response to your Python script so your real tool can run.

> [!NOTE]
> **Thinking-Model Caveat (Gemma 4 Default)**:
> Gemma 4 enables internal thinking traces by default, and if the word `"Observation:"` appears inside that hidden thought, the stop sequence can halt generation early. Our Lab 5A and 5B scripts automatically send `"think": false`, and interactive CLI tests pass `ollama run --think=false` (if you swap `FROM` to a non-thinking family like Qwen 2.5 or Llama 3.2, simply omit `--think=false`; the Python scripts fall back automatically).

---

## Mid-Module Checkpoint: Hands-On Lab 5A (Tuning the Engine)

Before we wire up our Python and PowerShell tool runners in Part B, let us get hands-on with our local Ollama engine in **Lab 5A**. Using whichever model you already pulled in Module 4, you will compile a custom `Modelfile`, inspect how stop sequences prevent hallucinated observations, and run a quick benchmark script comparing low temperature (`0.1`) against high temperature (`0.95`).

For the step-by-step walkthrough, sample Modelfile, and automated test script, open the standalone lab guide:

👉 **[Lab 5A Reference Guide: Tuning the Engine: Custom Modelfiles, Stop Sequences & Temperature Testing](/genai-for-tinkerers/labs/module5/lab5a/)**

### Lab 5A Key Takeaways & Checkpoint Goals
1. **Zero-Duplication Model Profiles**: Compile `secops-agent` from [`sample_modelfile.txt`](/genai-for-tinkerers/labs/module5/lab5a/sample_modelfile.txt) without duplicating base weights using `ollama create`.
2. **Temperature Comparison (`test_modelfile.py`)**: Run [`test_modelfile.py`](/genai-for-tinkerers/labs/module5/lab5a/test_modelfile.py) against a deterministic tune (`T=0.1`) and a high-variance tune (`T=0.95`) to see how temperature impacts syntax accuracy.
3. **Stop Sequence Verification**: Confirm that the model emits a clean ```` ```skill:...``` ```` block and pauses immediately to wait for the harness.

---

## 4. Part B: Walking the Four Touch Points of a Basic Harness

Now that our engine is tuned to emit clean tool requests, we need a harness to catch those requests and run our local scripts.

Remember our **Vibe-Coding Philosophy** from Module 3: as an IT Generalist, Systems Administrator, or Security Analyst, you do not need to sit down at a blank screen and type a few hundred lines of Python HTTP requests and subprocess wrappers from memory. You can give your AI pair-programmer a prompt describing the four touch points, generate the script, and then put on your Mechanic's hat to inspect each touch point.

Let us walk through the four touch points inside [`harness.py`](/genai-for-tinkerers/labs/module5/lab5b/harness.py) so you know exactly what to look for when vibe-coding or auditing your own rig. We talk directly to Ollama's native `/api/chat` endpoint using Python's built-in `urllib.request` rather than Lab 4B's `openai-python` package so `harness.py` stays completely zero-dependency while giving us native `"think": false` control over Gemma 4 reasoning models.

```text
+------------------------------------------------------------------------+
|                  INSIDE HARNESS.PY: THE 4 TOUCH POINTS                 |
|                                                                        |
|   [ User Mission Prompt ]                                              |
|              |                                                         |
|              v                                                         |
|   (Touch Point 4) ---> Send messages[] to Ollama (/api/chat)           |
|              |                                                         |
|              v                                                         |
|   [ Model Response ] -> Does it match SKILL_REGEX?                     |
|              |               * No  --> Print final answer & exit!      |
|              |               * Yes --> Extract tool_name & args        |
|              v                                                         |
|   (Touch Point 1) ---> Check TOOL_REGISTRY[tool_name]                  |
|              |               * Tier 1 (Safe) --> Continue              |
|              |               * Tier 2 (Risk) --> (Touch Point 3: HITL) |
|              v                                                         |
|   (Touch Point 2) ---> Run Python / PowerShell subprocess (shell=False)|
|              |                                                         |
|              v                                                         |
|   [ Capture stdout ] -> Append "Observation: <stdout>" to messages[]   |
|              |          and loop back for the next turn!               |
+------------------------------------------------------------------------+
```

### Touch Point 1: The Tool Registry (`TOOL_REGISTRY`)

Instead of letting the model run arbitrary filenames on your computer, a well-built harness uses an explicit allowlist dictionary. Every registered skill specifies which interpreter runs it (`python` or `powershell`), the exact file path on disk, and its **Security Risk Tier** (`1` or `2`):

```python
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
```

If the model hallucinates a tool name that is not in `TOOL_REGISTRY`, the harness refuses to run it and returns a helpful error message telling the model which tools actually exist.

### Touch Point 2: Polyglot Subprocess Runners (The Drivetrain)

Why do we call this a **polyglot** harness? Because in real enterprise environments, no single scripting language does everything best:
* **Python** is fantastic for cross-platform math, JSON parsing, API calls, and file checks (like [`disk_audit_skill.py`](/genai-for-tinkerers/labs/module5/lab5b/disk_audit_skill.py), which uses Python's standard [`shutil.disk_usage()`](https://docs.python.org/3/library/shutil.html#shutil.disk_usage) to compute exact gigabytes).
* **PowerShell** is unmatched on Windows endpoints and servers for querying WMI/CIM objects, event logs, and security posture (like [`defender_check_skill.ps1`](/genai-for-tinkerers/labs/module5/lab5b/defender_check_skill.ps1), which queries Microsoft's native [`Get-MpComputerStatus`](https://learn.microsoft.com/en-us/powershell/module/defender/get-mpcomputerstatus) cmdlet).

To run both safely from Python, our harness uses the standard [`subprocess.run()`](https://docs.python.org/3/library/subprocess.html#subprocess.run) module with two non-negotiable safety rules:
1. **Pass a Discrete List (`shell=False`)**: Never concatenate model-generated strings into a shell command with `shell=True`. Passing `[sys.executable, script_path] + args` ensures the operating system treats arguments strictly as data, not executable shell syntax.
2. **Enforce a Timeout (`timeout=15` or `timeout=20`)**: If a network check or PowerShell query hangs, `timeout` kills the stuck child process and returns a clean error string to the model so your loop never freezes indefinitely.

```python
def run_powershell_skill(script_path: str, args: list) -> str:
    """Runs a registered PowerShell skill with non-interactive flags."""
    cmd = [
        "powershell.exe",
        "-NoProfile",
        "-NonInteractive",
        "-ExecutionPolicy", "Bypass",
        "-File", script_path,
    ] + args
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20, check=False)
    return proc.stdout.strip() if proc.returncode == 0 else f"[ERROR] {proc.stderr.strip()}"
```

*(Note: The full `harness.py` also detects `powershell.exe` or `pwsh`, applies `-ExecutionPolicy Bypass` on Windows only, falls back gracefully if PowerShell is missing, and catches timeouts.)*

---

## 5. Touch Point 3 & 4: The Emergency Brake (2-Tier HITL Gate) & Feedback Loop

The biggest risk with local agents is not sci-fi sentience; it is an eager, literal-minded model taking a destructive shortcut. If you tell an unconstrained agent to resolve a high-CPU alert or contain a suspicious endpoint, it might decide to terminate a critical database service or disable the server's primary network interface.

In enterprise Security Operations Centers (SOCs), Security Orchestration, Automation, and Response (SOAR) platforms solve this with **tiered autonomy**. This design directly mitigates **Excessive Agency (LLM03:2026, formerly LLM06:2025)** in the [OWASP Top 10 for Large Language Model Applications](https://owasp.org/www-project-top-10-for-large-language-model-applications/) and enforces human oversight as outlined in the [NIST AI Risk Management Framework (AI RMF)](https://www.nist.gov/itl/ai-risk-management-framework):

* **Tier 1 (Safe / Read-Only Telemetry)**: Tools that only *read* state (`disk_audit_skill`, `defender_check_skill`) run automatically. The harness dispatches the script and feeds the `Observation:` back to the model without bothering the human Operator.
* **Tier 2 (State-Mutating / High-Risk)**: Any tool that changes system state, modifies network rules, or runs a shell command (`isolate_host`, `exec_cmd`) hits a hard **Human-in-the-Loop (HITL) Emergency Brake** in the terminal:

```text
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
 [!] HITL EMERGENCY BRAKE ENGAGED: TIER 2 ACTION INTERCEPTED
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
 Proposed Tool:  isolate_host
 Raw Arguments:  reason="Active malware alert"
 Tool Purpose:   Simulates host network containment (Requires HITL Approval).
----------------------------------------------------------------------
 Authorize this execution on the host? [Y/N]:
```

Think of this prompt as a physical **highway rumble strip**: if an Operator is multitasking in fast, automatic System 1 mode, the warning banner jolts them back into deliberate System 2 attention right before the vehicle makes a state-altering turn.

Even better, when the Operator types `N` to deny the action (or if the terminal closes unexpectedly or you press `Ctrl+C`, causing the brake to **fail closed** automatically), the harness does not crash. It simply appends `Observation: [ABORT] Action denied by human Operator. Do not re-attempt this command.` to the `messages` list and lets the model summarize the outcome gracefully.

> [!TIP]
> **Field Notes from the Server Room Floor**
> 
> * **Start Every Tool at Tier 2 Until Proven on the Dyno**: When you wire up a brand-new script in your home lab or workplace, set `"tier": 2` in `TOOL_REGISTRY` at first. Watch the exact arguments the model passes to your script over a dozen test runs. Only promote a tool to Tier 1 automatic execution once you have verified that it is strictly read-only and cannot be tricked into modifying state.
> * **Least-Privilege Service Accounts**: Remember that `subprocess.run()` inherits the operating system permissions of the user who launched `python harness.py`. Always run your agent harness under a standard, non-administrative user account rather than an elevated Administrator shell.

---

## Hands-On Lab 5B: Wiring the Drivetrain (The Vibe-Coded Basic Harness)

In **Lab 5B**, you will bring all four touch points together. You will inspect (or vibe-code) the compact, single-file [`harness.py`](/genai-for-tinkerers/labs/module5/lab5b/harness.py) script, run a multi-step Tier 1 diagnostic mission that combines Python and PowerShell telemetry automatically, test the Tier 2 HITL emergency brake on a simulated network containment command, and observe how the brake stops an indirect prompt injection hidden inside a log entry.

For the complete walkthrough, vibe-coding prompt template, and scripts, open the standalone lab guide:

👉 **[Lab 5B Reference Guide: Wiring the Drivetrain: Vibe-Coding a Basic Polyglot Agent Harness with HITL Safety Gates](/genai-for-tinkerers/labs/module5/lab5b/)**

### Lab 5B Objectives & Touch Points
1. **Inspect & Vibe-Code `harness.py`**: Trace the four touch points (`TOOL_REGISTRY`, subprocess runners, `hitl_emergency_brake`, and the `/api/chat` loop).
2. **Test 1 (Tier 1 Auto-Execution)**: Run a live health audit where the agent calls `disk_audit_skill.py` (Python) and `defender_check_skill.ps1` (PowerShell) automatically and synthesizes a unified report.
3. **Test 2 (Tier 2 HITL Brake)**: Trigger `isolate_host` and test both Operator denial (`N`) and Operator approval (`Y`).
4. **Test 3 (Spotting the Next Challenge)**: Feed a simulated poisoned log entry into the harness, watch the Tier 2 brake catch the rogue `exec_cmd` call, and see why we need deeper memory and input armor in Modules 6 and 7.

---

## 6. Summary & How This Sets Up Modules 6, 7, and 8

Take a step back and look at what you have built by the end of Module 5. With one short `Modelfile` and one compact, zero-dependency Python file in `harness.py` (roughly 340 lines including docstrings, comments, thinking-model handling, and fail-closed safety guards), you have a working local agent running on your own hardware. There is no black-box magic: you can see the prompt go in, watch the model ask for a skill, see Python and PowerShell run the check, and control the emergency brake with your own keyboard.

At the same time, keeping `harness.py` this simple makes two architectural gaps easy to spot:

1. **Gap 1: Amnesia When the Script Ends (Solved in Module 6)**:
   * Look at `messages = [{"role": "user", "content": user_prompt}]` inside `harness.py`. Right now, our conversation history lives inside a temporary Python list in RAM. The moment `harness.py` finishes and exits to the terminal, the agent forgets everything it just discovered. And if a log output is 50,000 lines long, stuffing it directly into `messages` will overflow the context window.
   * In **Module 6: Enterprise Cognitive Memory & Hybrid RAG Architecture**, we plug a persistent flight recorder (SQLite + hybrid search) right into this harness so your agent remembers past incidents across runs without bloating its context window.
2. **Gap 2: Unfiltered Observations Entering the Prompt (Solved in Module 7)**:
   * Look at the end of the loop in `harness.py`: `messages.append({"role": "user", "content": f"Observation:\n{obs}"})`. Whatever raw text comes back from a log file or network query gets pasted straight into the conversation! In Lab 5B's final test, our Tier 2 HITL brake saved us when a poisoned log entry tricked the model into calling `exec_cmd`.
   * In **Module 7: AI-Augmented Workflows & Automation**, we bolt a Bull-Bar and Prompt Guard circuit breaker in front of the engine to sanitize untrusted logs *before* the model can be tricked.
3. **Bringing It All Together (Module 8)**:
   * In **Module 8**, we take our completed rig (local engine + polyglot harness + SQLite memory + Prompt Guard armor) onto the capstone test track and cover the governance rules required to pitch or deploy it responsibly at work.

---

## Module Discussion Questions

1. **The Four Touch Points**: If a colleague tells you that building an AI agent requires a heavyweight software engineering framework, how would you explain the four basic touch points of an agent harness in plain shop-floor terms?
2. **Low Temperature vs. Stop Sequences**: What specific failure occurs during tool calling when `temperature` is set too high (`0.9+`), and what different failure occurs when `PARAMETER stop "Observation:"` is omitted from the Modelfile?
3. **Low Gear (Deterministic Helpers)**: Why is it better to let a 15-line Python script (`shutil.disk_usage`) calculate disk utilization percentages rather than passing raw byte counts to an LLM and asking the model to do the division?
4. **Tier 1 vs. Tier 2 Boundaries**: Suppose you are adding a new PowerShell skill to `TOOL_REGISTRY` that clears expired DNS cache entries (`Clear-DnsClientCache`). Would you classify it as Tier 1 or Tier 2, and why?

---

<div class="module-nav">
  <a href="/genai-for-tinkerers/Module4.html" class="module-nav-link prev">
    <span class="module-nav-label">Previous Module</span>
    <span class="module-nav-title">← Module 4: Local Open-Weight Inference & Hardware Architecture</span>
  </a>
  <div class="module-nav-link next" style="opacity: 0.6; pointer-events: none;" title="Module 6 coming soon">
    <span class="module-nav-label">Next Module</span>
    <span class="module-nav-title">Mod 6 coming soon</span>
  </div>
</div>

</div>
