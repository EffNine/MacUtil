# MacUtilTUI

Terminal UI for macOS system administration, built with [Textual](https://textual.textualize.io/).

**Requires macOS.** The app exits on non-Darwin hosts.

## Install

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Or install as a package (console script `macutiltui`):

```bash
pip install -e .
```

## Run

```bash
python main.py
# or
macutiltui
```

## Tabs

| Tab | Purpose |
|-----|---------|
| System | Host, hardware, CPU/memory, root volume |
| Disks | List volumes; mount / unmount / verify / info |
| Network | Interfaces, Wi-Fi SSID, proxies |
| Processes | List/search; SIGTERM / SIGKILL / custom signal |
| Services | launchd list; start / stop |
| Updates | `softwareupdate` check and install |
| Security | FileVault, firewall, Gatekeeper, SIP, remote login |
| Brew | Homebrew list, update, upgrade, cleanup, doctor |

## Keybindings

| Key | Action |
|-----|--------|
| `Ctrl+Q` | Quit |
| `Ctrl+R` | Refresh active tab |
| `Ctrl+T` | Focus tab bar |
| `1`–`8` | Jump to a tab |
| `/` | Focus search/filter (Processes, Services, Brew) |
| `R` | Refresh focused panel |
| `?` | Help |
| `Esc` | Close dialog / help |

Destructive actions (kill process, unmount, stop service, install updates, brew upgrade) ask for confirmation (`Y`/`N` or Esc). Long-running commands run in background workers so the UI stays responsive. Each tab shows a status line with load progress and last-updated time.

## Notes

- Many actions need admin privileges on a real Mac; failures show the command error in the log or table.
- Homebrew tab requires [brew](https://brew.sh) on `PATH`.
