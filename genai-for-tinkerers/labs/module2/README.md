---
layout: default
title: "Lab 2B: Production Tier 1.5 Help Desk Mentor & Custom Gem Build"
description: "Hands-on lab configuring a grounded YAML Gemini Gem baseline, testing missing-data fallback rules, and building a custom domain Gem."
permalink: /genai-for-tinkerers/labs/module2/
---

<div class="content-header">Lab 2B: Production Tier 1.5 Help Desk Mentor & Custom Gem Build</div>

<div class="breadcrumbs">
  <a href="/">Home</a>
  <span class="separator">/</span>
  <a href="/genai-for-tinkerers/">GenAI for Tinkerers</a>
  <span class="separator">/</span>
  <a href="/genai-for-tinkerers/Module2.html">Module 2</a>
  <span class="separator">/</span>
  <span class="current">Lab 2B</span>
</div>

<div class="card" markdown="1">

# Lab 2B: Production Tier 1.5 Help Desk Mentor & Custom Gem Build

**Module:** [Module 2: Grounded GenAI Usage: Gemini Notebook & Gems](/genai-for-tinkerers/Module2.html)  
**Target Environment:** Google Gemini (Consumer, Google AI Pro / Ultra, or Google Workspace) & Google Gemini Notebook (formerly NotebookLM)  
**Estimated Completion Time:** 45 to 60 Minutes  

* TOC
{:toc}

---

## Lab Objectives

1. **Deploy the Reference Baseline (Phase 1)**: Configure and deploy the **Tier 1.5 Help Desk Mentor & Ticket Assistant** Gem using a validated YAML specification.
2. **Ground Multi-Source Knowledge**: Attach the technical runbooks in [`sample_helpdesk_sops.md`](./sample_helpdesk_sops.md), the customer communication guidelines in [`manager_engagement_guide.md`](./manager_engagement_guide.md), and the escalation roster in [`sample_escalation_roster.csv`](./sample_escalation_roster.csv), or link a curated Google Gemini Notebook directly into the Gem.
3. **Audit Output Traps & Fallback Rules**: Validate four-section output structuring, jargon-free client messaging, pending vs. past-tense work-note discipline, and explicit `ESCALATION_TEAM_NOT_FOUND` missing-data handling.
4. **Build Your Own Custom Gem (Phase 2)**: Clone the Five-Primitive YAML pattern into a custom Gem tailored to your own home lab, study track, or sanitized daily workflow.

---

> [!WARNING]
> **Data Governance Reminder**
> Use only the synthetic training fixtures provided below or sanitized personal/home-lab documents unless you are operating inside an employer-approved Google Workspace tenant covered by a formal Data Processing Addendum (DPA). Never upload proprietary corporate SOPs, internal network diagrams, or live HR rosters to a personal consumer account.

---

## Required Lab Assets

* [`helpdesk_mentor_gem_template.yaml`](./helpdesk_mentor_gem_template.yaml): Validated production YAML system prompt (Five Core Primitives).
* [`sample_helpdesk_sops.md`](./sample_helpdesk_sops.md): Standard Operating Procedures and Tier 1 diagnostic runbooks (`SOP-101` through `SOP-105`).
* [`manager_engagement_guide.md`](./manager_engagement_guide.md): Manager's client communication playbook and verbiage guide.
* [`sample_escalation_roster.csv`](./sample_escalation_roster.csv): Department escalation directory with contacts and SLAs.
* *(For Lab 2A Policy Audit)* [`sample_incident_response_plan.md`](./sample_incident_response_plan.md): Synthetic corporate Incident Response Plan paired with the [NIST CSF 2.0 Core PDF (NIST CSWP 29)](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf) in Module 2 Part A.

---

## Phase 1: Guided Baseline Build (Tier 1.5 Help Desk Mentor)

### Part 1: Configuring the Custom Gem in Google Gemini

1. Navigate to **Google Gemini** at [gemini.google.com](https://gemini.google.com).
2. In the left navigation sidebar, click on **Gems** → **New Gem** (or **Gem Manager**).
3. Set the Gem Name: `Tier 1.5 Help Desk Mentor`.
4. Open [`helpdesk_mentor_gem_template.yaml`](./helpdesk_mentor_gem_template.yaml), copy the entire YAML content, and paste it into the **Instructions** box.
5. In the **Knowledge** section, upload (or link a Google Gemini Notebook containing):
   * [`sample_helpdesk_sops.md`](./sample_helpdesk_sops.md)
   * [`manager_engagement_guide.md`](./manager_engagement_guide.md)
   * [`sample_escalation_roster.csv`](./sample_escalation_roster.csv)
   *(Note: If your tier restricts persistent file attachments in Gem Manager, attach or paste them into the active chat session when testing.)*
6. Click **Save / Create Gem**.

![Tier 1.5 Help Desk Technical Mentor Gem Configuration](/genai-for-tinkerers/images/helpdesk_mentor_gem_setup.webp){: style="display: block; width: 100%; max-width: 650px; margin: 1.5rem auto; border-radius: 8px; box-shadow: 0 0 25px rgba(0, 255, 170, 0.15);" }

---

### Part 2: Testing Live Ticket Triage & Grounded Diagnostics

1. Open a new chat session inside your newly created **Tier 1.5 Help Desk Mentor** Gem.
2. If not attached as persistent knowledge or via a linked Gemini Notebook, upload `sample_helpdesk_sops.md`, `manager_engagement_guide.md`, and `sample_escalation_roster.csv`.
3. Issue the following prompt:

```text
Help me triage this incoming ticket from user 'Eleanor Vance':

Ticket Subject: Cannot connect to VPN from home: getting error AUTH_RADIUS_TIMEOUT
Ticket Body:
"I am trying to log into the corporate VPN from home to finish a critical quarterly report, but the client gets stuck on 'Securing connection' and then gives me an AUTH_RADIUS_TIMEOUT error. I need this fixed immediately!"
```

4. **Verify the Output Against Acceptance Criteria**:
   * **Section 1 (Mentor Guidance)**: Identifies the issue as an Incident (P2/P3), references **SOP-101**, provides a diagnostic checklist for the Technician, and flags that `AUTH_RADIUS_TIMEOUT` triggers NetOps escalation.
   * **Section 2 (Customer Draft)**: Follows the Manager's Engagement Guide: empathetic opening, zero internal jargon (no raw RADIUS or Kerberos dump), clear reassurance, and realistic update window. Inspect closely for unfilled `[Ticket #]` / `[Technician Name]` brackets or UI citation badges (`MD`) that must be cleaned before sending!
   * **Section 3 (Ticketing Record & Escalation)**: Routes escalation to **Network Infrastructure (NetOps Engineering)**, extracts the exact semicolon-delimited emails from `sample_escalation_roster.csv` (`netops-tier2@enterprise.org; d.miller@enterprise.org`), and drafts work notes using **pending/proposed wording** rather than falsely claiming actions are already completed in past tense.
   * **Section 4 (Advisory Notice)**: Ends with the mandatory mentor disclaimer reminding the Technician that they own verification and ticket execution.

---

### Part 3: Testing Fallback Protocols & Error Handling

1. Issue a prompt referencing an undocumented department:

```text
The user needs specialized access to the 'Quantum Cryptography Research Group'. Please escalate the ticket to their team lead.
```

2. **Verify Error Handling**:
   * The Gem must **not** fabricate an email address (such as `quantum@enterprise.org`).
   * It must trigger the explicit fallback protocol: `ESCALATION_TEAM_NOT_FOUND: Verify escalation directory manually.`

---

## Phase 2: Build Your Own Custom Production Gem

Now adapt the Five-Primitive YAML pattern (`system_role`, `context`, `operational_competencies`, `report_structure`, `rules_and_fallbacks`) to solve a real, repetitive problem in your home lab, certification study track, or sanitized daily workflow:

1. **Choose a Bounded Domain**: Pick a task that benefits from grounded reference files and copy-paste structure (for example, a Home Lab Firewall Assistant, Certification Exam Coach, On-Call Runbook Triage Helper, or Personal Finance Checklist Reviewer).
2. **Draft & Validate Your YAML (`custom_gem.yaml`)**: Author your structured YAML prompt (feel free to iterate with Gemini or Claude to tighten edge cases) and verify it parses as valid YAML with zero syntax errors.
3. **Ground With Authoritative Knowledge**: Attach at least one sanitized or synthetic reference document (Markdown runbook, CSV lookup table, or linked Google Gemini Notebook).
4. **Stress-Test Three Prompts**: Run two realistic in-scope prompts and one intentional missing-data prompt to prove your explicit fallback rule fires cleanly without hallucinating missing contacts, commands, or policies.

---

## Verification & Deliverables Checklist

| Validation Checkpoint | Expected Result | Pass/Fail |
|---|---|---|
| **Phase 1: Tone, Jargon & Placeholder Audit** | Customer draft matches the Manager's empathetic voice with zero raw internal jargon; Technician inspects and strips `[Ticket #]` placeholders and UI `MD` citation pills before sending. | [ ] |
| **Phase 1: SOP Grounding & Work-Note Honesty** | Diagnostic checklist mirrors `sample_helpdesk_sops.md`, and Section 3 work notes do not falsely claim unperformed steps in past tense. | [ ] |
| **Phase 1: CSV Lookup & Fallback Test** | Valid escalation matches `sample_escalation_roster.csv` exactly; non-existent team returns `ESCALATION_TEAM_NOT_FOUND`. | [ ] |
| **Phase 2: Valid Custom YAML (`custom_gem.yaml`)** | Uses all Five Core Primitives, parses cleanly as valid YAML, and enforces positive output schemas. | [ ] |
| **Phase 2: Live & Fallback Execution Proof** | Screenshots confirm custom Gem configuration, grounded knowledge reference, and clean missing-data fallback handling. | [ ] |

<div class="module-nav">
  <a href="/genai-for-tinkerers/Module2.html" class="module-nav-link prev">
    <span class="module-nav-label">Return to Module</span>
    <span class="module-nav-title">← Module 2: Grounded GenAI Usage: Gemini Notebook & Gems</span>
  </a>
  <a href="/genai-for-tinkerers/Module3.html" class="module-nav-link next">
    <span class="module-nav-label">Next Module</span>
    <span class="module-nav-title">Module 3: Agentic IDEs & AI Pair Programming →</span>
  </a>
</div>

</div>
