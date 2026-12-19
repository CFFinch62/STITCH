"""Frankie LanguageProvider: syntax highlighting and script execution for Stitch IDE.

Supports multiple execution modes via a toolbar combo box:
  - Run     — frankiec run <file>
  - Test    — frankiec test <file>
  - Check   — frankiec check <file>
  - Format  — frankiec fmt --write <file>
  - Build   — frankiec build <file>
  - Bundle  — frankiec bundle <file>
  - Test + Coverage — frankiec test --coverage <file>

Keyword and builtin lists track Frankie v1.22 (the frozen "Book" version).
"""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path
from typing import Callable, List, Optional

from PyQt6.QtCore import QProcess, QSettings
from PyQt6.QtGui import QTextDocument
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QWidget

from app import frankie_cli
from app.language import LanguageProvider
from app.syntax import HighlightRule, RuleBasedHighlighter, keyword_rule
from app.themes import SyntaxColors

# ── Frankie keyword and builtin lists ────────────────────────────────────────

FRANKIE_CONTROL_KEYWORDS = [
    "def", "end", "if", "elsif", "else", "unless", "while", "until", "for",
    "in", "do", "begin", "rescue", "ensure", "case", "when", "return", "next",
    "break", "raise", "require", "stitch", "import", "error", "test", "enum",
    "benchmark", "breakpoint", "spawn", "timeout", "await", "loop", "const",
    "record", "then",
]

FRANKIE_PRINT_KEYWORDS = ["puts", "print", "p", "pp"]

FRANKIE_LOGICAL_OPERATORS = ["and", "or", "not"]

FRANKIE_BUILTINS = [
    # Math & stats
    "sum", "mean", "median", "stdev", "variance", "min", "max", "abs", "sqrt",
    "floor", "ceil", "clamp", "seq", "linspace", "rep", "round",
    # Math intrinsics (v1.22)
    "sin", "cos", "tan", "asin", "acos", "atan", "atan2",
    "exp", "log", "log10", "log2", "factorial", "gcd", "lcm",
    # Matrix math (v1.22)
    "matrix_new", "matrix_identity", "matrix_shape", "matrix_transpose",
    "matrix_scale", "matrix_multiply",
    # Complex numbers (v1.22)
    "complex_new", "complex_real", "complex_imag", "complex_conj",
    "complex_abs",
    # Random
    "rand", "rand_int", "rand_float", "rand_seed", "random", "sample",
    "shuffle",
    # Type
    "length", "vec", "to_int", "to_float", "to_str",
    "is_integer", "is_float", "is_string", "is_vector", "is_nil", "is_bool",
    # Collections
    "zip", "unzip",
    # I/O
    "input", "input_int", "input_float",
    "file_read", "file_read_base64", "file_write", "file_append",
    "file_lines", "file_exists", "file_delete", "file_rename", "file_copy",
    "file_mkdir", "dir_exists", "dir_list",
    # String
    "paste", "sprintf", "template", "format",
    # Regex
    "matches", "match", "match_all", "sub", "gsub", "regex",
    # JSON / CSV
    "json_parse", "json_dump", "json_encode", "json_read", "json_write",
    "csv_parse", "csv_dump", "csv_read", "csv_write",
    # HTTP / web
    "http_get", "http_post", "http_put", "http_delete",
    "web_app", "response", "json_response", "html_response", "halt",
    "redirect", "render", "render_file", "partial", "session",
    "ws_connect",
    # Database
    "db_open",
    # Date/time
    "now", "today", "date_from", "date_parse", "clock_ms",
    # System
    "exit", "argv", "env", "shell", "exec_cmd", "dotenv",
    # Terminal primitives (v1.20)
    "term_raw_on", "term_raw_off", "term_key", "term_size", "term_clear",
    "term_render", "term_hide_cursor", "term_show_cursor", "term_is_tty",
    "beep",
    # Path
    "path_join", "path_dirname", "path_basename", "path_extname",
    "path_stem", "path_absolute", "path_expand",
    # URL
    "url_encode", "url_decode",
    # Testing
    "assert_eq", "assert_neq", "assert_true", "assert_nil", "assert_not_nil",
    "assert_match", "assert_raises", "assert_raises_typed", "assert_approx_eq",
    "assert_in", "run_tests", "stub", "unstub",
    # Crypto / encoding
    "hmac_sign", "hmac_verify", "base64_encode", "base64_decode",
    # Network
    "tcp_serve", "tcp_connect", "tcp_listen", "udp_send", "udp_listen",
    # Misc
    "sleep", "times", "parallel_map",
]

FRANKIE_CONSTANTS = ["true", "false", "nil", "PI", "E"]

# Gradual type annotations (v1.19): def area(w: Float, h: Float = 1.0)
FRANKIE_TYPE_NAMES = [
    "Int", "Integer", "Float", "Number", "String", "Str", "Bool", "Boolean",
    "Vector", "Hash", "Lambda", "Range", "Nil", "Any",
]

# ── Auto-indent / auto-dedent keyword sets ───────────────────────────────────

FRANKIE_INDENT_AFTER_KEYWORDS = [
    "def", "if", "elsif", "else", "unless", "while", "until", "for", "case",
    "when", "begin", "rescue", "ensure", "record", "enum", "test",
    "benchmark", "loop",
]

# Trailing `do` (with optional block params, e.g. `.each do |x|`) also opens
# a block, even though `do` isn't the first word of the line.
FRANKIE_INDENT_AFTER_SUFFIX = re.compile(r"\bdo(\s*\|[^|]*\|)?\s*$")

FRANKIE_DEDENT_KEYWORDS = ["end", "else", "elsif", "when", "rescue", "ensure"]


def _frankie_rules() -> List[HighlightRule]:
    """Build syntax highlighting rules for the Frankie language."""
    return [
        # Keywords
        keyword_rule(FRANKIE_CONTROL_KEYWORDS, "keyword"),
        keyword_rule(FRANKIE_PRINT_KEYWORDS, "keyword"),
        keyword_rule(FRANKIE_LOGICAL_OPERATORS, "operator"),

        # Builtins
        keyword_rule(FRANKIE_BUILTINS, "builtin"),

        # Constants
        keyword_rule(FRANKIE_CONSTANTS, "literal"),

        # Type annotation names
        keyword_rule(FRANKIE_TYPE_NAMES, "builtin"),

        # Numbers: scientific notation, underscored, floats, integers
        HighlightRule(re.compile(r"\b\d[\d_]*\.[\d_]*(?:[eE][+-]?\d+)?\b"), "number"),
        HighlightRule(re.compile(r"\b\d[\d_]*[eE][+-]?\d+\b"), "number"),
        HighlightRule(re.compile(r"\b\d[\d_]*\b"), "number"),

        # Double-quoted strings (with interpolation markers)
        HighlightRule(re.compile(r'"(?:\\.|[^"\\])*"'), "string"),

        # Single-quoted strings
        HighlightRule(re.compile(r"'(?:\\.|[^'\\])*'"), "string"),

        # Heredoc start marker
        HighlightRule(re.compile(r"<<~[A-Z_]+"), "string"),

        # String interpolation delimiters inside strings
        HighlightRule(re.compile(r"#\{"), "keyword"),

        # Comments
        HighlightRule(re.compile(r"#(?!\{).*$"), "comment"),

        # Symbols (:name) — also loop labels: `loop :outer do`, `break :outer`
        HighlightRule(re.compile(r":[a-zA-Z_][a-zA-Z0-9_]*"), "literal"),

        # Pipe operator
        HighlightRule(re.compile(r"\|>"), "operator"),

        # Range operators
        HighlightRule(re.compile(r"\.{2,3}"), "operator"),

        # Lambda arrow
        HighlightRule(re.compile(r"->"), "operator"),

        # Comparison / match operators
        HighlightRule(re.compile(r"==|!=|<=|>=|=~|<|>"), "operator"),

        # Arithmetic operators
        HighlightRule(re.compile(r"\*\*|//|[+\-*/%]"), "operator"),

        # Assignment operators (compound)
        HighlightRule(re.compile(r"\|\|=|\+=|-=|\*=|/=|%=|\*\*=|//="), "operator"),

        # Method calls (.method_name)
        HighlightRule(re.compile(r"\.([a-zA-Z_][a-zA-Z0-9_]*[?!]?)"), "identifier"),

        # Function definitions
        HighlightRule(re.compile(r"(?<=\bdef\s)\s*([a-zA-Z_][a-zA-Z0-9_]*[?!]?)"), "builtin"),
    ]


class FrankieHighlighter(RuleBasedHighlighter):
    """Syntax highlighter for Frankie .fk files."""

    def __init__(self, document: QTextDocument, syntax_colors: SyntaxColors):
        super().__init__(document, syntax_colors, _frankie_rules())


# ── Execution modes ──────────────────────────────────────────────────────────

MODES = {
    "run":    "Run",
    "test":   "Test",
    "check":  "Check",
    "fmt":    "Format",
    "build":  "Build",
    "bundle": "Bundle",
    "coverage": "Test + Coverage",
}

# Modes that only make sense against a real saved file (they write next to it)
MODES_REQUIRING_FILE = {"fmt", "build", "bundle"}

# Programs using these need a real tty, which the Console panel is not.
_NEEDS_TTY_RE = re.compile(
    r'^\s*stitch\s+["\']frankiegame["\']|\bterm_raw_on\b|\bterm_key\b',
    re.M,
)


def needs_tty(source: str) -> bool:
    """True if the program uses the terminal game engine / raw key input."""
    return bool(_NEEDS_TTY_RE.search(source))

DEFAULT_MODE = "run"


class FrankieLanguageProvider(LanguageProvider):
    """Runs Frankie programs with a selectable execution mode."""

    def __init__(self):
        self._settings = QSettings("StitchIDE", "Stitch IDE")
        saved = self._settings.value("frankie/mode", DEFAULT_MODE)
        self._mode = saved if saved in MODES else DEFAULT_MODE
        self._process: Optional[QProcess] = None
        self._temp_path: Optional[Path] = None
        self._on_finished_callback: Optional[Callable[[int], None]] = None

    @property
    def name(self) -> str:
        return "Frankie"

    @property
    def file_extensions(self) -> List[str]:
        return [".fk"]

    def indent_after_keywords(self) -> List[str]:
        return FRANKIE_INDENT_AFTER_KEYWORDS

    def indent_after_suffix_pattern(self):
        return FRANKIE_INDENT_AFTER_SUFFIX

    def dedent_keywords(self) -> List[str]:
        return FRANKIE_DEDENT_KEYWORDS

    def create_highlighter(
        self, document: QTextDocument, syntax_colors: SyntaxColors
    ) -> FrankieHighlighter:
        return FrankieHighlighter(document, syntax_colors)

    def create_toolbar_widget(self, parent: QWidget) -> QWidget:
        container = QWidget(parent)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(8, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(QLabel("Mode:"))

        combo = QComboBox(container)
        for key, label in MODES.items():
            combo.addItem(label, key)
        index = combo.findData(self._mode)
        combo.setCurrentIndex(index if index >= 0 else 0)
        combo.currentIndexChanged.connect(
            lambda idx: self._set_mode(combo.itemData(idx))
        )
        layout.addWidget(combo)
        return container

    def _set_mode(self, key: str) -> None:
        if key in MODES:
            self._mode = key
            self._settings.setValue("frankie/mode", key)

    def run(self, source: str, terminal) -> None:
        """Execute source in the currently selected toolbar mode."""
        self.run_mode(self._mode, source, terminal)

    def run_mode(
        self,
        mode: str,
        source: str,
        terminal,
        on_finished: Optional[Callable[[int], None]] = None,
    ) -> bool:
        """Execute source in an explicit mode. Returns False if nothing ran.

        on_finished(exit_code) is called when the process ends.
        """
        if mode not in MODES:
            mode = DEFAULT_MODE
        self._stop_process()

        if not frankie_cli.is_available():
            terminal.write(f"\n[error] {frankie_cli.NOT_FOUND_MESSAGE}")
            return False

        # If the main window's current editor has a saved file path, operate
        # on that file directly. Otherwise, write the buffer to a temp file.
        file_path = self._get_current_file_path(terminal)
        using_temp = False

        if file_path is None:
            if mode in MODES_REQUIRING_FILE:
                terminal.write(
                    f"\n[{MODES[mode]}] Save the file first — this mode "
                    "writes its result next to the source file."
                )
                return False
            tmp = tempfile.NamedTemporaryFile(
                mode="w", suffix=".fk", delete=False, encoding="utf-8"
            )
            tmp.write(source)
            tmp.close()
            self._temp_path = Path(tmp.name)
            file_path = str(self._temp_path)
            using_temp = True
        else:
            file_path = str(file_path)

        args = self._build_args(mode, file_path)

        terminal.write(f"\n> {MODES[mode]} ({os.path.basename(file_path)})")
        if mode == "run" and needs_tty(source):
            terminal.write(
                "[note] This program uses terminal key input (frankiegame / "
                "term_key), which needs a real terminal. Use Frankie → Run in "
                "External Terminal to play it."
            )

        process = QProcess()
        frankie_cli.configure_process(process, args)

        # Set working directory to the file's directory
        if not using_temp:
            process.setWorkingDirectory(os.path.dirname(file_path))

        self._on_finished_callback = on_finished
        self._wire_process(process, terminal)
        self._process = process
        process.start()
        return True

    def is_running(self) -> bool:
        return (
            self._process is not None
            and self._process.state() != QProcess.ProcessState.NotRunning
        )

    def stop(self, terminal=None) -> None:
        """Kill the running program, if any."""
        if self.is_running():
            self._stop_process()
            if terminal is not None:
                terminal.write("\n[Process stopped]")

    @staticmethod
    def _build_args(mode: str, file_path: str) -> List[str]:
        """Build frankiec CLI arguments for a mode."""
        if mode == "test":
            return ["test", file_path]
        elif mode == "coverage":
            return ["test", "--coverage", file_path]
        elif mode == "check":
            return ["check", file_path]
        elif mode == "fmt":
            return ["fmt", "--write", file_path]
        elif mode == "build":
            return ["build", file_path]
        elif mode == "bundle":
            return ["bundle", file_path]
        return ["run", file_path]

    def _get_current_file_path(self, terminal) -> Optional[str]:
        """Try to get the current file path from the editor tab."""
        try:
            main_window = terminal.parent()
            while main_window is not None:
                if hasattr(main_window, '_current_editor'):
                    editor = main_window._current_editor()
                    if editor and editor.file_path:
                        return str(editor.file_path)
                    return None
                main_window = main_window.parent()
        except Exception:
            pass
        return None

    def handle_input(self, text: str, terminal) -> None:
        if (
            self._process is not None
            and self._process.state() == QProcess.ProcessState.Running
        ):
            self._process.write((text + "\n").encode("utf-8"))
        else:
            terminal.write("[No running process to receive input]")

    def _wire_process(self, process: QProcess, terminal) -> None:
        process.readyReadStandardOutput.connect(
            lambda: self._forward_output(process, terminal)
        )
        process.readyReadStandardError.connect(
            lambda: self._forward_error(process, terminal)
        )
        process.finished.connect(
            lambda code, _status: self._on_finished(code, terminal)
        )
        process.errorOccurred.connect(
            lambda err: self._on_error(err, process, terminal)
        )

    def _on_error(self, err, process: QProcess, terminal) -> None:
        terminal.write(f"[error] {process.errorString()}")
        if err == QProcess.ProcessError.FailedToStart:
            # `finished` is never emitted for a process that didn't start.
            terminal.write(f"[error] {frankie_cli.NOT_FOUND_MESSAGE}")
            self._cleanup_temp_files()
            self._process = None
            self._on_finished_callback = None

    def _forward_output(self, process: QProcess, terminal) -> None:
        data = bytes(process.readAllStandardOutput().data())
        if data:
            terminal.write(
                frankie_cli.strip_ansi(
                    data.decode("utf-8", errors="replace")
                ).rstrip("\n")
            )

    def _forward_error(self, process: QProcess, terminal) -> None:
        data = bytes(process.readAllStandardError().data())
        if data:
            terminal.write(
                frankie_cli.strip_ansi(
                    data.decode("utf-8", errors="replace")
                ).rstrip("\n")
            )

    def _on_finished(self, exit_code: int, terminal) -> None:
        terminal.write(f"\n[Process exited with code {exit_code}]")
        self._cleanup_temp_files()
        self._process = None
        callback, self._on_finished_callback = self._on_finished_callback, None
        if callback is not None:
            callback(exit_code)

    def _stop_process(self) -> None:
        process, self._process = self._process, None
        self._on_finished_callback = None
        if process is not None:
            # Disconnect first so the killed process's `finished` signal
            # can't clobber the state of the run that replaces it.
            try:
                process.finished.disconnect()
                process.errorOccurred.disconnect()
            except TypeError:
                pass
            process.kill()
            process.waitForFinished(1000)
        self._cleanup_temp_files()

    def _cleanup_temp_files(self) -> None:
        if self._temp_path is not None and self._temp_path.exists():
            self._temp_path.unlink(missing_ok=True)
        self._temp_path = None
