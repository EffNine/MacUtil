"""Safe subprocess wrapper for all macOS command execution."""

import logging
import shlex
import subprocess

logger = logging.getLogger("macutiltui")


def run_command(cmd: list[str] | str, timeout: int = 15, shell: bool = False) -> tuple[int | None, str, str]:
    """Run a command and return (returncode, stdout, stderr).

    Args:
        cmd: list of strings (preferred) or a string (split with shlex)
        timeout: seconds before killing the process
        shell: if True, run via shell (use only when necessary)

    Returns:
        tuple (returncode, stdout, stderr) or (None, "", error_msg) on failure.
    """
    try:
        if isinstance(cmd, str) and not shell:
            cmd = shlex.split(cmd)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=shell,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        logger.error("Command timed out after %ss: %s", timeout, cmd)
        return None, "", f"Command timed out after {timeout}s"
    except FileNotFoundError:
        name = cmd[0] if isinstance(cmd, (list, tuple)) and cmd else cmd
        logger.error("Command not found: %s", name)
        return None, "", f"Command not found: {name}"
    except Exception as e:
        logger.error("Command failed: %s — %s", cmd, e)
        return None, "", str(e)
