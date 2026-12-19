"""Single place that knows how to find and launch `frankiec`.

Every panel that shells out to Frankie (run, check, REPL, stitch manager,
docs) goes through this module, so the lookup rules and the user's
configured path live in exactly one spot.

Lookup order (first hit wins):
  1. The path set in Preferences → Frankie (a `frankiec` launcher, a
     `frankiec.py`, or the Frankie install/repo folder)
  2. The FRANKIEC environment variable (same forms accepted)
  3. `frankiec` on PATH
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import sys
from typing import Callable, List, Optional, Tuple

from PyQt6.QtCore import QObject, QProcess

# Formatting with anything older deletes comments and can drop parentheses
# that change what the code computes (fixed upstream in Frankie v1.22.3).
MIN_SAFE_FMT_VERSION = (1, 22, 3)

_ANSI_RE = re.compile(r"\033\[[0-9;]*m")
_VERSION_RE = re.compile(r"v?(\d+)\.(\d+)(?:\.(\d+))?")

_configured_path: str = ""
_detected_version: Optional[Tuple[int, int, int]] = None


def strip_ansi(text: str) -> str:
    return _ANSI_RE.sub("", text)


# ── Locating frankiec ────────────────────────────────────────────────────────

def set_configured_path(path: str) -> None:
    """Set the user's Preferences value. Empty string means auto-detect."""
    global _configured_path, _detected_version
    path = (path or "").strip()
    if path != _configured_path:
        _detected_version = None
    _configured_path = path


def configured_path() -> str:
    return _configured_path


def _resolve_candidate(path: str) -> Optional[str]:
    """Turn a user-supplied file or folder into a launchable frankiec path."""
    path = os.path.expanduser(path.strip())
    if not path:
        return None
    if os.path.isfile(path):
        return path
    if os.path.isdir(path):
        for rel in (
            "frankiec",
            os.path.join("bin", "frankiec"),
            "frankiec.py",
            "frankiec.bat",
            os.path.join("bin", "frankiec.bat"),
        ):
            candidate = os.path.join(path, rel)
            if os.path.isfile(candidate):
                return candidate
    return None


def find_frankiec() -> Optional[str]:
    """Return the frankiec to launch, or None if none can be found."""
    for candidate in (_configured_path, os.environ.get("FRANKIEC", "")):
        resolved = _resolve_candidate(candidate) if candidate else None
        if resolved:
            return resolved
    return shutil.which("frankiec")


def is_available() -> bool:
    return find_frankiec() is not None


def _python_program() -> str:
    # In a PyInstaller build sys.executable is the IDE itself, not Python.
    if not getattr(sys, "frozen", False) and sys.executable:
        return sys.executable
    return shutil.which("python3") or shutil.which("python") or "python3"


def command(args: List[str]) -> Tuple[str, List[str]]:
    """Return (program, arguments) that runs `frankiec <args>`.

    If frankiec can't be found the bare name is returned so the process
    fails with a clear "failed to start" error instead of silently no-oping.
    """
    path = find_frankiec()
    if path is None:
        return "frankiec", list(args)
    if path.endswith(".py") or not os.access(path, os.X_OK):
        # A .py entry point, or a launcher script without its exec bit set
        # (both are Python files in a Frankie checkout).
        if not path.lower().endswith((".bat", ".cmd", ".exe")):
            return _python_program(), [path] + list(args)
    return path, list(args)


def configure_process(process: QProcess, args: List[str]) -> None:
    """Point a QProcess at `frankiec <args>`."""
    program, arguments = command(args)
    process.setProgram(program)
    process.setArguments(arguments)


NOT_FOUND_MESSAGE = (
    "frankiec was not found. Set its location in "
    "Edit → Preferences → Frankie (or put frankiec on your PATH)."
)


# ── Running short commands ───────────────────────────────────────────────────

def run_async(
    parent: QObject,
    args: List[str],
    on_done: Callable[[str, int], None],
    cwd: Optional[str] = None,
) -> QProcess:
    """Run `frankiec <args>`, collect stdout+stderr, call on_done(output, code).

    on_done receives exit code -1 if the process could not be started.
    """
    process = QProcess(parent)
    configure_process(process, args)
    process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
    if cwd:
        process.setWorkingDirectory(cwd)
    state = {"done": False}

    def finish(code: int) -> None:
        if state["done"]:
            return
        state["done"] = True
        output = bytes(process.readAllStandardOutput().data()).decode(
            "utf-8", errors="replace"
        )
        on_done(output, code)
        process.deleteLater()

    process.finished.connect(lambda code, _status: finish(code))
    process.errorOccurred.connect(
        lambda err: finish(-1)
        if err == QProcess.ProcessError.FailedToStart
        else None
    )
    process.start()
    return process


# ── Version ──────────────────────────────────────────────────────────────────

def parse_version(text: str) -> Optional[Tuple[int, int, int]]:
    m = _VERSION_RE.search(text or "")
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)


def detected_version() -> Optional[Tuple[int, int, int]]:
    """Version from the last successful query_version(), or None if unknown."""
    return _detected_version


def version_string(version: Optional[Tuple[int, int, int]]) -> str:
    return "v" + ".".join(str(n) for n in version) if version else "unknown"


def query_version(
    parent: QObject,
    callback: Callable[[Optional[Tuple[int, int, int]]], None],
) -> None:
    """Ask frankiec for its version; callback gets a tuple or None."""

    def done(output: str, code: int) -> None:
        global _detected_version
        version = parse_version(strip_ansi(output)) if code == 0 else None
        _detected_version = version
        callback(version)

    if not is_available():
        done("", -1)
        return
    run_async(parent, ["version"], done)


# ── External terminal ────────────────────────────────────────────────────────

def _terminal_command(shell_line: str) -> Optional[Tuple[str, List[str]]]:
    """Find a terminal emulator and build the command that runs shell_line."""
    if sys.platform == "darwin":
        script = (
            'tell application "Terminal"\n'
            "  activate\n"
            f"  do script {_applescript_quote(shell_line)}\n"
            "end tell"
        )
        return "osascript", ["-e", script]

    if sys.platform.startswith("win"):
        return "cmd", ["/c", "start", "Frankie", "cmd", "/k", shell_line]

    candidates = [
        ("x-terminal-emulator", ["-e", "bash", "-c", shell_line]),
        ("gnome-terminal", ["--", "bash", "-c", shell_line]),
        ("konsole", ["-e", "bash", "-c", shell_line]),
        ("xfce4-terminal", ["-x", "bash", "-c", shell_line]),
        ("kitty", ["bash", "-c", shell_line]),
        ("alacritty", ["-e", "bash", "-c", shell_line]),
        ("xterm", ["-e", "bash", "-c", shell_line]),
    ]
    preferred = os.environ.get("TERMINAL", "")
    if preferred and shutil.which(preferred):
        candidates.insert(0, (preferred, ["-e", "bash", "-c", shell_line]))
    for program, arguments in candidates:
        if shutil.which(program):
            return program, arguments
    return None


def _applescript_quote(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def run_in_external_terminal(args: List[str], cwd: str) -> Optional[str]:
    """Run `frankiec <args>` in a real terminal window (needed for anything
    that wants a tty: frankiegame, term_key(), the --debug stepper).

    Returns None on success, or an error message.
    """
    if not is_available():
        return NOT_FOUND_MESSAGE
    program, arguments = command(args)

    if sys.platform.startswith("win"):
        import subprocess
        shell_line = subprocess.list2cmdline([program] + arguments)
    else:
        run = " ".join(shlex.quote(part) for part in [program] + arguments)
        shell_line = (
            f"cd {shlex.quote(cwd)} && {run}; "
            'echo; read -n 1 -s -r -p "[Finished — press any key to close]"'
        )
        if sys.platform == "darwin":
            shell_line += "; exit"

    terminal = _terminal_command(shell_line)
    if terminal is None:
        return (
            "No terminal emulator found. Install one (e.g. xterm) or set the "
            "TERMINAL environment variable."
        )
    started, _pid = QProcess.startDetached(terminal[0], terminal[1], cwd)
    if not started:
        return f"Could not start terminal: {terminal[0]}"
    return None
