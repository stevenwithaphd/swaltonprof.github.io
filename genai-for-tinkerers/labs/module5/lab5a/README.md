---
layout: default
title: "Lab 5A: Tuning the Engine: Custom Modelfiles, Stop Sequences & Temperature Testing"
description: "Hands-on lab compiling a custom Ollama Modelfile and testing how temperature and stop sequences govern tool-calling reliability."
permalink: /genai-for-tinkerers/labs/module5/lab5a/
---

<div class="content-header">Lab 5A: Tuning the Engine: Custom Modelfiles, Stop Sequences & Temperature Testing</div>

<div class="breadcrumbs">
  <a href="/">Home</a>
  <span class="separator">/</span>
  <a href="/genai-for-tinkerers/">GenAI for Tinkerers</a>
  <span class="separator">/</span>
  <a href="/genai-for-tinkerers/Module5.html">Module 5</a>
  <span class="separator">/</span>
  <span class="current">Lab 5A</span>
</div>

<div class="card" markdown="1">

# Lab 5A: Tuning the Engine: Custom Modelfiles, Stop Sequences & Temperature Testing

**Module:** [Module 5: Custom Autonomous Agent Harnesses & Tool Runners](/genai-for-tinkerers/Module5.html)  
**Target Environment:** Windows, macOS, or Linux (Command Line / Terminal with Ollama)  
**Estimated Completion Time:** 25 Minutes  

* TOC
{:toc}

---

## Lab Objectives

1. **Reuse Your Existing Local Weights**: Inspect your local `ollama list` from Module 4 and point a custom `Modelfile` at your existing model without re-downloading multi-gigabyte files.
2. **Compile a Custom Agent Profile (`secops-agent`)**: Bake system instructions, tool formatting rules, context limits (`num_ctx`), and stop sequences (`Observation:`) into a reusable Ollama profile.
3. **Compare Low vs. High Temperature (`0.1` vs. `0.95`)**: Compare your deterministic profile (`secops-agent` at `T=0.1`) against a high-temperature creative profile (`triage-creative` at `T=0.95`) to observe how temperature affects tool-call syntax.
4. **Run the Automated Syntax Check (`test_modelfile.py`)**: Verify that your tuned engine emits clean ```` ```skill:skill_name(...)``` ```` blocks and pauses immediately without inventing fake tool output.

---

## Required Lab Assets

* [`sample_modelfile.txt`](/genai-for-tinkerers/labs/module5/lab5a/sample_modelfile.txt): Starter Ollama `Modelfile` profile for `secops-agent`.
* [`test_modelfile.py`](/genai-for-tinkerers/labs/module5/lab5a/test_modelfile.py): Lightweight Python verification script that tests tool-call syntax consistency across multiple runs.

**Getting the Files**: Clone the course repository or download both linked files into one local folder (use Right-Click → Save Link As, since `.txt` files open inline in most browsers). On Linux or macOS, substitute `python3` anywhere you see `python`.

---

## Scenario Overview

In [Lab 4B](/genai-for-tinkerers/labs/module4/lab4b/), you spun up the headless [Ollama](https://ollama.com/) daemon and queried base open-weight models. For simplicity, this walkthrough standardizes on the **Gemma 4** family (`gemma4:e4b` default, scaling from `e2b` to `31b`), while keeping multi-model stop tokens and fallbacks built into the starter files if you swap engines. However, a base model does not know what tools exist in your harness or how to format a tool request so a Python script can catch it.

Before bolting our Python and PowerShell tool runners onto the engine in [Lab 5B](/genai-for-tinkerers/labs/module5/lab5b/), we first tune the engine's Electronic Control Unit (ECU) using an [Ollama Modelfile](https://docs.ollama.com/modelfile). In this 25-minute checkpoint lab, you will compile your `secops-agent` profile and see firsthand why low temperature (`0.1`) and a stop sequence (`Observation:`) are essential for reliable tool calling.

---

## Part 1: Checking Your Base Engine & Inspecting the Modelfile

### Step 1: Check Which Model You Already Have Installed
Open your terminal or PowerShell window and list the models currently cached in your local Ollama service bay:

```bash
ollama list
```

Pick a **Gemma 4** size already in your list (`gemma4:e4b` is the default, and `e2b`, `12b`, `26b`, and `31b` all share the exact same Modelfile). *(On a tight 4GB laptop, you can also swap `FROM` to a smaller download like `qwen3:4b` or `llama3.2:3b`.)*

### Where Are the Tools?
**Lab 5A does not run any tools yet.** The four tools listed inside `sample_modelfile.txt` live in [Lab 5B](/genai-for-tinkerers/labs/module5/lab5b/), where `harness.py` catches the model's text tags and executes them. In Lab 5A, we only teach `secops-agent` their names and exact tag format so we can verify syntax and stop sequences first:

| Tool Name | Runs Via (in Lab 5B) | Risk Tier | What It Does |
|---|---|---|---|
| `disk_audit_skill` | Python (`disk_audit_skill.py`) | Tier 1 (Auto) | Checks total, used, and free disk space. |
| `defender_check_skill` | PowerShell (`defender_check_skill.ps1`) | Tier 1 (Auto) | Checks Windows Defender status and signature age. |
| `isolate_host` | PowerShell (`isolate_host.ps1`) | Tier 2 (HITL) | Simulated host network containment (asks `[Y/N]`). |
| `exec_cmd` | Built-in handler (`harness.py`) | Tier 2 (HITL) | Simulated OS command (asks `[Y/N]`). |

### Step 2: Inspect `sample_modelfile.txt`
Navigate to the Lab 5A directory (`genai-for-tinkerers/labs/module5/lab5a/`) and open [`sample_modelfile.txt`](/genai-for-tinkerers/labs/module5/lab5a/sample_modelfile.txt):

```dockerfile
FROM gemma4:e4b

PARAMETER temperature 0.1
PARAMETER top_p 0.9
PARAMETER num_ctx 16384

PARAMETER stop "Observation:"
PARAMETER stop "<turn|>"
PARAMETER stop "<|im_end|>"
PARAMETER stop "<end_of_turn>"
PARAMETER stop "<|eot_id|>"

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

*(Sizing tip: `gemma4:e4b` (`5.5 GB`) is our default for 8GB-12GB rigs, while `gemma4:12b` (`7.6 GB`), `gemma4:26b` (`17 GB`), and `gemma4:31b` scale up for larger GPUs or unified memory. Remember from [Lab 4B](/genai-for-tinkerers/labs/module4/lab4b/) that Ollama's default `gemma4:e2b` tag ships in higher precision at `7.2 GB` on disk, so stick to `gemma4:e4b` on 8GB-12GB cards and swap `FROM` to `qwen3:4b` or `llama3.2:3b` on tight 4GB-6GB laptops.)*

---

## Part 2: Compiling and Smoke-Testing `secops-agent`

### Step 1: Compile the Profile with `ollama create`
**Check line 1 first**: Make sure `FROM` matches a model already in your `ollama list`, or Ollama will download `gemma4:e4b` (`5.5 GB`) automatically.

Run the `ollama create` command to build the `secops-agent` profile from `sample_modelfile.txt`:

```bash
ollama create secops-agent -f sample_modelfile.txt
```

Notice that compilation finishes quickly without re-downloading or duplicating the multi-gigabyte base weights (as long as your `FROM` model is already in `ollama list`), because Ollama layers the `Modelfile` metadata on top of your existing GGUF layers.

### Step 2: Inspect the Compiled Blueprint
Verify that your system prompt and parameters are registered inside Ollama:

```bash
ollama show secops-agent --modelfile
```

### Step 3: Run a Single-Turn Smoke Test
Ask `secops-agent` to check the disk space on drive `C:\`:

```bash
ollama run --think=false secops-agent "Drive C: is throwing a low space warning. Check the disk utilization on C:."
```

*(If you swapped `FROM` to a non-thinking model such as `qwen2.5-coder` or `llama3.2`, or see a flag error, simply omit `--think=false`.)*

**What to look for in the output**:
1. The model emits the exact code-fenced tag: ```` ```skill:disk_audit_skill(drive="C:\\")``` ````.
2. Because we included `PARAMETER stop "Observation:"`, the model **stops talking immediately** after requesting the tool rather than inventing fake gigabyte numbers!
3. **It is supposed to look unfinished**: `ollama run` cannot execute Python scripts on its own. Seeing a clean skill tag followed by an immediate stop (with zero invented gigabyte numbers) is a full PASS; Lab 5B builds the script that catches this tag and runs it. *(Note: `test_modelfile.py` and Lab 5B's `harness.py` pass `"think": false` automatically on `/api/chat` and retry cleanly without `"think"` if your base model does not support thinking.)*

---

## Part 3: Testing Low vs. High Temperature (`0.1` vs. `0.95`)

Why did we set `PARAMETER temperature 0.1` in `sample_modelfile.txt`? Let us run a quick side-by-side experiment to see what happens when temperature is cranked up.

### Step 1: Create a High-Temperature Variant
Copy `sample_modelfile.txt` to a temporary file named `Modelfile.creative`:

```bash
# On Windows (PowerShell):
Copy-Item sample_modelfile.txt Modelfile.creative

# On Linux or macOS (Bash/Zsh):
cp sample_modelfile.txt Modelfile.creative
```

Open `Modelfile.creative`, change `PARAMETER temperature 0.1` to `PARAMETER temperature 0.95` (you can also raise `top_p` to `0.99`), and keep the same `FROM` tag as your `secops-agent` profile. Then compile it as `triage-creative`:

```bash
ollama create triage-creative -f Modelfile.creative
```

### Step 2: Run `test_modelfile.py`
Use the included [`test_modelfile.py`](/genai-for-tinkerers/labs/module5/lab5a/test_modelfile.py) script to send the same diagnostic prompt five times to both `secops-agent` (`T=0.1`) and `triage-creative` (`T=0.95`). Use `python3` on Linux/macOS, and pass `--url http://<host>:11434` if Ollama runs on another machine:

```bash
python test_modelfile.py --models secops-agent triage-creative --runs 5
```

*(Note: 10 sequential calls can take 20 to 60 seconds depending on your hardware. The `3 / 5` score below is illustrative: modern Gemma 4 models may still pass `4 / 5` or `5 / 5` at `T=0.95`, so watch the per-run logs for `(+N chars extra chatter)`, quote changes, or parameter drift compared to `T=0.1`.)*

```text
======================================================================
 SUMMARY COMPARISON
======================================================================
 Model Name             | Valid Tool Syntax  | Hallucinated Observations
----------------------------------------------------------------------
 secops-agent           | 5 / 5              | 0 / 5
 triage-creative        | 3 / 5              | 0 / 5
======================================================================
```

When you are finished testing `triage-creative`, you can remove the test profile cleanly while keeping `secops-agent` ready for Lab 5B:

```bash
ollama rm triage-creative
```

---

## Verification & Checkpoint Checklist

| Validation Check | Expected Outcome | Status |
|---|---|---|
| **Profile Compilation (`ollama create`)** | `secops-agent` compiles cleanly without re-downloading base weights and appears in `ollama list`. | [ ] |
| **Stop Sequence Enforcement** | Model outputs ```` ```skill:disk_audit_skill(...)``` ```` and stops without inventing a fake `Observation:` block. | [ ] |
| **Syntax Consistency (`test_modelfile.py`)** | `secops-agent` (`T=0.1`) achieves `5 / 5` valid regex matches in `test_modelfile.py`. | [ ] |

---

<div class="module-nav">
  <a href="/genai-for-tinkerers/Module5.html" class="module-nav-link prev">
    <span class="module-nav-label">Back to Module</span>
    <span class="module-nav-title">← Module 5: Custom Autonomous Agent Harnesses</span>
  </a>
  <a href="/genai-for-tinkerers/labs/module5/lab5b/" class="module-nav-link next">
    <span class="module-nav-label">Next Lab</span>
    <span class="module-nav-title">Lab 5B: Wiring the Drivetrain (Basic Harness) →</span>
  </a>
</div>

</div>
