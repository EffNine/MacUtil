"""Safe subprocess wrapper for all macOS command execution."""

import shlex
import subprocess
import logging

logger = logging.getLogger("macutiltui")


def run_command(cmd, timeout=15, shell=False):
    """Run a command and return (returncode, stdout, stderr).

    Args:
        cmd: string or list of strings (command + args)
        timeout: seconds before killing the process
        shell: if True, run via shell (use only when necessary)

    Returns:
        tuple (returncode, stdout, stderr) or (None, "", error_msg) on timeout.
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
        logger.error(f"Command timed out after {timeout}s: {cmd}")
        return None, "", f"Command timed out after {timeout}s"
    except FileNotFoundError:
        logger.error(f"Command not found: {cmd}")
        return None, "", f"Command not found: {cmd}"
    except Exception as e:
        logger.error(f"Command failed: {cmd} — {e}")
        return None, "", str(e)
