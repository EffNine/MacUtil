"""Helper functions to parse output of common macOS commands."""

import re


def parse_ps_output(stdout: str) -> list[dict[str, str]]:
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


def parse_diskutil_list(stdout: str) -> list[dict[str, str]]:
    """Parse `diskutil list` output to extract identifier, type, name, size.

    Matches lines like:
        0:   disk0s1      Apple_APFS         Container disk1   500.1 GB
    The size is always the last two whitespace-separated tokens (number + unit).
    """
    devices: list[dict[str, str]] = []
    for line in stdout.split("\n"):
        m = re.match(r"^\s*\d+:\s+(\S+)\s+(.*)$", line)
        if not m:
            continue
        dtype = m.group(1)
        rest = m.group(2).strip()
        # Size is always the last two tokens: e.g. "500.1 GB", "1.0 TB", "524 MB"
        parts = rest.split()
        if len(parts) < 3:
            continue
        size = f"{parts[-2]} {parts[-1]}"
        name = " ".join(parts[:-2])
        devices.append(
            {
                "identifier": dtype,
                "type": dtype,
                "name": name,
                "size": size,
            }
        )
    return devices


def parse_df_output(stdout: str) -> list[dict[str, str]]:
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


def parse_vm_stat(stdout: str) -> dict[str, int]:
    """Parse `vm_stat` output into a dict of page counts."""
    data = {}
    for line in stdout.split("\n"):
        m = re.match(r"^([^:]+):\s*(\d+)\.?$", line.strip())
        if m:
            key = m.group(1).strip()
            data[key] = int(m.group(2))
    return data


def parse_softwareupdate_list(stdout: str) -> list[dict[str, str]]:
    """Parse `softwareupdate -l` output into a list of updates.

    macOS output format (multi-line):
        * Package Name
           Package Name (1.2MB, 2024-01-01)
    Also handles legacy single-line format:
        * Package Name (1.2MB, 2024-01-01)
    """
    updates: list[dict[str, str]] = []
    pending_name: str | None = None
    for line in stdout.split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        # Asterisk line: "* Package Name"
        m = re.match(r"\*\s+(.+)", stripped)
        if m:
            pending_name = m.group(1).strip()
            continue
        # Indented detail line: "(1.2MB, 2024-01-01)" or "Package Name (1.2MB, ...)"
        if pending_name:
            m2 = re.search(r"\(([^)]+)\)", stripped)
            if m2:
                updates.append({"name": pending_name, "version": m2.group(1).strip()})
            else:
                # Single-line format: "* Name (info)" already captured name; grab version
                m3 = re.search(r"\(([^)]+)\)", stripped)
                if m3:
                    updates.append({"name": pending_name, "version": m3.group(1).strip()})
            pending_name = None
    return updates


def parse_brew_list(stdout: str) -> list[dict[str, str]]:
    """Parse `brew list --formula/--cask --versions` output."""
    packages = []
    for line in stdout.strip().split("\n"):
        parts = line.split()
        if parts:
            packages.append({"name": parts[0], "versions": parts[1:]})
    return packages


def parse_brew_outdated(stdout: str) -> list[dict[str, str]]:
    """Parse `brew outdated` output (flexible column layouts).

    Format:  name current_version -> latest_version
    Or:      name (bottled)
    """
    outdated: list[dict[str, str]] = []
    for line in stdout.strip().split("\n"):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) >= 4 and parts[2] == "->":
            outdated.append(
                {
                    "name": parts[0],
                    "current": parts[1],
                    "latest": parts[3],
                }
            )
        elif len(parts) >= 3:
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
