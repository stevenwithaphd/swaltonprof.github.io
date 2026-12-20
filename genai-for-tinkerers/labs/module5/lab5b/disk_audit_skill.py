#!/usr/bin/env python3
"""
disk_audit_skill.py
Tier 1 Safe Python Skill for auditing filesystem disk utilization.
Uses Python's built-in shutil.disk_usage() for deterministic capacity math.
"""

from __future__ import annotations

import os
import shutil
import sys

NAME = "disk_audit_skill"
DESCRIPTION = "disk_audit_skill(drive='C:\\') - Audits total, used, and free storage capacity."
TIMEOUT_SECONDS = 15.0
RISK_TIER = 1  # Tier 1: Safe / Read-Only Telemetry


def run(drive: str | None = None) -> str:
    """Queries filesystem capacity and returns a formatted telemetry string."""
    if not drive:
        drive = "C:\\" if os.name == "nt" else "/"
    # Normalize Windows drive root if passed as 'C:' without trailing slash
    if os.name == "nt" and len(drive) == 2 and drive.endswith(":"):
        drive += "\\"
    elif os.name != "nt" and drive.upper().startswith("C:"):
        drive = "/"

    try:
        total, used, free = shutil.disk_usage(drive)
        gb = 1024 ** 3
        utilization = (used / total) * 100 if total > 0 else 0.0
        status = "CRITICAL (LOW DISK)" if (free / gb) < 15 else "HEALTHY"
        return (
            f"Storage Audit for Drive {drive}:\n"
            f" - Total Capacity: {total / gb:.2f} GB\n"
            f" - Used Storage:   {used / gb:.2f} GB ({utilization:.1f}%)\n"
            f" - Free Storage:   {free / gb:.2f} GB\n"
            f" - Status:         {status}"
        )
    except Exception as exc:
        return f"[ERROR] Unable to query drive {drive}: {exc}"


if __name__ == "__main__":
    target_drive = sys.argv[1] if len(sys.argv) > 1 else None
    print(run(target_drive))
