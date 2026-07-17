"""Helper functions to parse output of common macOS commands."""

import re


def parse_ps_output(stdout):
    """Parse `ps aux` output into a list of dicts."""
    lines = stdout.strip().split("\n")
    if not lines:
        return []
    # header line
    header = re.split(r"\s+", lines[0].strip())
    records = []
    for line in lines[1:]:
        parts = line.rsplit(maxsplit=len(header) - 1)
        if len(parts) < len(header):
            continue
        record = dict(zip(header, parts))
        records.append(record)
    return records


def parse_diskutil_list(stdout):
    """Parse `diskutil list` output to extract device nodes and names."""
    devices = []
    for line in stdout.split("\n"):
        m = re.match(r"^\s+\d+:\s+(\S+)\s+(.*?)\s+(\S+)\s+(\S+)\s+(.*)$", line)
        if m:
            devices.append(
                {
                    "identifier": m.group(1),
                    "type": m.group(2),
                    "size": m.group(3),
                    "mount": m.group(5).strip() if len(m.group(5).strip()) > 0 else "None",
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
    return updates


def parse_brew_list(stdout):
    """Parse `brew list --formula --versions` output."""
    packages = []
    for line in stdout.strip().split("\n"):
        parts = line.split()
        if parts:
            packages.append({"name": parts[0], "versions": parts[1:]})
    return packages


def parse_brew_outdated(stdout):
    """Parse `brew outdated` output."""
    outdated = []
    for line in stdout.strip().split("\n"):
        parts = line.split()
        if len(parts) >= 3:
            outdated.append(
                {
                    "name": parts[0],
                    "current": parts[1].strip("()"),
                    "latest": parts[2].strip("()"),
                }
            )
    return outdated
