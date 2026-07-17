"""Helper functions to parse output of common macOS commands."""

import re


def parse_ps_output(stdout):
    """Parse `ps -axo pid,user,%cpu,%mem,comm` output into a list of dicts."""
    lines = stdout.strip().split("\n")
    if not lines:
        return []
    records = []
    for line in lines[1:]:
        parts = line.strip().split(maxsplit=4)
        if len(parts) < 5:
            continue
        pid, user, cpu, mem, cmd = parts
        # Guard against BSD `ps -e` env leakage after the command name
        if "=" in cmd:
            cmd = cmd.split(None, 1)[0]
        records.append(
            {
                "PID": pid,
                "USER": user,
                "%CPU": cpu,
                "%MEM": mem,
                "COMMAND": cmd,
            }
        )
    return records


def parse_diskutil_list(stdout):
    """Parse `diskutil list` output to extract identifier, type, name, size."""
    devices = []
    for line in stdout.split("\n"):
        m = re.match(r"^\s+\d+:\s+(\S+)\s+(.*)$", line)
        if not m:
            continue
        dtype = m.group(1)
        rest = m.group(2).strip()
        parts = rest.rsplit(maxsplit=2)
        if len(parts) < 3:
            continue
        devices.append(
            {
                "identifier": parts[2],
                "type": dtype,
                "name": parts[0],
                "size": parts[1],
            }
        )
    return devices


def parse_df_output(stdout):
    """Parse `df -h` output into a list of dicts."""
    lines = stdout.strip().split("\n")
    if not lines:
        return []
    records = []
    for line in lines[1:]:
        parts = line.split()
        if len(parts) >= 6:
            records.append(
                {
                    "filesystem": parts[0],
                    "size": parts[1],
                    "used": parts[2],
                    "avail": parts[3],
                    "use_percent": parts[4],
                    "mounted_on": " ".join(parts[5:]),
                }
            )
    return records


def parse_vm_stat(stdout):
    """Parse `vm_stat` output into a dict of page counts."""
    data = {}
    for line in stdout.split("\n"):
        m = re.match(r"^([^:]+):\s*(\d+)\.?$", line.strip())
        if m:
            key = m.group(1).strip()
            data[key] = int(m.group(2))
    return data


def parse_softwareupdate_list(stdout):
    """Parse `softwareupdate -l` output into a list of updates."""
    updates = []
    for line in stdout.split("\n"):
        m = re.match(r"\s*\*\s*(.*?)\s+\(([^)]+)\)", line)
        if m:
            updates.append({"name": m.group(1).strip(), "version": m.group(2).strip()})
            continue
        m2 = re.match(r"\s*Label:\s*(.+?)\s+\(([^)]+)\)", line)
        if m2:
            updates.append({"name": m2.group(1).strip(), "version": m2.group(2).strip()})
    return updates


def parse_brew_list(stdout):
    """Parse `brew list --formula/--cask --versions` output."""
    packages = []
    for line in stdout.strip().split("\n"):
        parts = line.split()
        if parts:
            packages.append({"name": parts[0], "versions": parts[1:]})
    return packages


def parse_brew_outdated(stdout):
    """Parse `brew outdated` output (flexible column layouts)."""
    outdated = []
    for line in stdout.strip().split("\n"):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) >= 3:
            outdated.append(
                {
                    "name": parts[0],
                    "current": parts[1].strip("()"),
                    "latest": parts[2].strip("()"),
                }
            )
        elif parts:
            outdated.append({"name": parts[0], "current": "", "latest": ""})
    return outdated
