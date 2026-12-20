# Corporate Incident Response Plan (Synthetic Lab Training Fixture)

**Organization**: Enterprise Information Technology Services (Fictional Lab Organization)  
**Document Revision**: 2026.1  
**Owner**: Information Security & IT Operations  
**Scope**: All corporate endpoints, cloud identity tenants, and production network infrastructure.

---

## 1. Purpose & Authority

This Incident Response Plan (IRP) defines how the Security Operations Center (SOC) and IT Operations detect, triage, contain, and report security incidents. All Analysts, Systems Administrators, and Engineers are required to follow these procedures during confirmed or suspected security events.

---

## 2. Severity Classification & Internal Notification SLAs

| Severity Tier | Operational Criteria | Initial Internal Notification SLA | Escalation Target |
| :--- | :--- | :--- | :--- |
| **P1 (Critical)** | Active ransomware, domain compromise, confirmed unauthorized access to production customer databases, or widespread outage affecting >25% of staff. | Within **1 Hour** of detection | CISO, IT Director, SOC Lead |
| **P2 (High)** | Compromised privileged user account, confirmed phishing credential harvest, or isolated malware execution on a single corporate workstation. | Within **4 Hours** of detection | SOC Lead, IT Operations Manager |
| **P3 (Medium)** | Blocked intrusion attempt, policy violation (such as unauthorized remote access tooling), or suspicious outbound DNS beaconing without confirmed execution. | Within **24 Hours** of detection | SOC Queue & Systems Administration Team |
| **P4 (Low)** | False positive alert, routine vulnerability scan noise, or minor configuration drift with no active threat indicator. | Next business day (weekly digest) | Ticketing Log Only |

---

## 3. Incident Lifecycle Workflow

### 3.1 Detection & Initial Triage
1. Tier 1 Analysts review incoming SIEM and EDR alerts, verify affected hostnames and user accounts, and assign an initial severity tier (P1 through P4).
2. All investigative findings, timestamps, and affected host identifiers must be logged inside the internal ticketing system.

### 3.2 Containment & Eradication
1. For P1 and P2 incidents, the SOC Lead authorizes immediate endpoint network isolation via the EDR console and revokes active identity sessions in Okta / Entra ID.
2. Systems Administrators preserve volatile evidence and firewall logs prior to wiping or re-imaging compromised hosts.

### 3.3 Internal Escalation & Communications
1. The SOC Lead notifies the IT Director and CISO by phone and internal incident chat channel within the internal notification SLA windows listed in Section 2.
2. Executive leadership receives a final summary email once the incident is formally closed and systems return to normal operation.
3. *(Known Policy Gap for Lab Audit)*: External communications to Legal Counsel, cyber insurance carriers, state or federal regulators, affected customers, and third-party vendors are handled *"on an ad-hoc basis by senior leadership as needed."* No documented criteria, statutory timelines, designated external contacts, or ongoing mid-incident update cadence exist in this revision.

---

## 4. Post-Incident Review

Within **10 business days** of resolving a P1 or P2 incident, the SOC Lead and IT Operations Manager conduct an internal lessons-learned review and update internal runbooks (`sample_helpdesk_sops.md`). External threat intelligence sharing with peer organizations or ISAC partners is currently optional and undocumented.
