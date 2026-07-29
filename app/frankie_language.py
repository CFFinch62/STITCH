"""Frankie LanguageProvider: syntax highlighting and script execution for Stitch IDE.

Supports multiple execution modes via a toolbar combo box:
  - Run     — frankiec run <file>
  - Test    — frankiec test <file>
  - Check   — frankiec check <file>
  - Format  — frankiec fmt --write <file>
  - Build   — frankiec build <file>
  - Bundle  — frankiec bundle <file>
"""

from __future__ import annotations

import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Dict, List, Optional

from PyQt6.QtCore import QProcess, QSettings
from PyQt6.QtGui import QTextDocument
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QWidget

from app.language import LanguageProvider
from app.syntax import HighlightRule, RuleBasedHighlighter, keyword_rule
from app.themes import SyntaxColors

# ── Frankie keyword and builtin lists ────────────────────────────────────────

FRANKIE_CONTROL_KEYWORDS = [
    "def", "end", "if", "elsif", "else", "unless", "while", "until", "for",
    "in", "do", "begin", "rescue", "ensure", "case", "when", "return", "next",
    "break", "raise", "require", "stitch", "import", "error", "test", "enum",
    "benchmark", "breakpoint", "spawn", "timeout", "loop", "const", "record",
    "then",
]

FRANKIE_PRINT_KEYWORDS = ["puts", "print", "p", "pp"]

FRANKIE_LOGICAL_OPERATORS = ["and", "or", "not"]

FRANKIE_BUILTINS = [
    # Math & stats
    "sum", "mean", "median", "stdev", "variance", "min", "max", "abs", "sqrt",
    "floor", "ceil", "clamp", "seq", "linspace", "rep", "round",
    # Type
    "length", "vec", "to_int", "to_float", "to_str",
    "is_integer", "is_float", "is_string", "is_vector", "is_nil", "is_bool",
    # I/O
    "input", "input_int", "input_float",
    "file_read", "file_write", "file_append", "file_lines", "file_exists",
    "file_delete", "file_rename", "file_copy", "file_mkdir",
    "dir_exists", "dir_list",
    # String
    "paste", "sprintf", "template", "format",
    # Regex
    "matches", "match", "match_all", "sub", "gsub", "regex",
    # JSON / CSV
    "json_parse", "json_dump", "json_encode", "json_read", "json_write",
    "csv_parse", "csv_dump", "csv_read", "csv_write",
    # HTTP
    "http_get", "http_post", "http_put", "http_delete",
    "web_app", "response", "json_response", "html_response", "halt",
    "ws_connect",
    # Database
    "db_open",
    # Date/time
    "now", "today", "date_from", "date_parse",
    # System
    "exit", "argv", "env", "shell", "dotenv",
    # Path
    "path_join", "path_dirname", "path_basename", "path_extname",
    "path_stem", "path_absolute", "path_expand",
    # URL
    "url_encode", "url_decode",
    # Testing
    "assert_eq", "assert_true", "assert_false", "assert_nil", "assert_not_nil",
    "assert_match", "assert_raises", "assert_raises_typed", "assert_approx_eq",
    "assert_in", "run_tests",
    # Crypto / encoding
    "hmac_sign", "base64_encode", "base64_decode",
    # Network
    "tcp_serve", "tcp_connect", "udp_send",
    # Misc
    "sleep", "times", "parallel_map", "type_of",
]

FRANKIE_CONSTANTS = ["true", "false", "nil"]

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

        # Symbols (:name)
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
}

DEFAULT_MODE = "run"


def _find_frankiec() -> str:
    """Locate the frankiec.py entry point.

    Search order:
      1. `frankiec` on PATH (installed via install.py)
      2. Known Frankie repo location
      3. Fall back to 'frankiec' and hope for the best
    """
    # Check if frankiec wrapper is on PATH
    which = shutil.which("frankiec")
    if which:
        return which

    # Known repo location
    known_path = os.path.expanduser(
        "~/Dropbox/Programming/Languages_and_Code/Programming_Projects/"
        "Programming_Tools/LANGUAGES/Frankie/frankiec.py"
    )
    if os.path.exists(known_path):
        return known_path

    return "frankiec"


class FrankieLanguageProvider(LanguageProvider):
    """Runs Frankie programs with a selectable execution mode."""

    def __init__(self):
        self._settings = QSettings("StitchIDE", "Stitch IDE")
        saved = self._settings.value("frankie/mode", DEFAULT_MODE)
        self._mode = saved if saved in MODES else DEFAULT_MODE
        self._process: Optional[QProcess] = None
        self._temp_path: Optional[Path] = None
        self._frankiec = _find_frankiec()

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
        """Execute source in the currently selected mode."""
        self._stop_process()

        # Determine the file to operate on
        # If terminal's parent (the main window) has a current editor with a
        # saved file path, use that directly. Otherwise, write to a temp file.
        file_path = self._get_current_file_path(terminal)
        using_temp = False

        if file_path is None:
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

        # Build the command arguments based on mode
        args = self._build_args(file_path)

        terminal.write(f"\n> {MODES[self._mode]} ({os.path.basename(file_path)})")

        process = QProcess()

        # Determine if frankiec is a Python script or a wrapper
        if self._frankiec.endswith(".py"):
            process.setProgram("python3")
            process.setArguments([self._frankiec] + args)
        else:
            process.setProgram(self._frankiec)
            process.setArguments(args)

        # Set working directory to the file's directory
        if not using_temp:
            process.setWorkingDirectory(os.path.dirname(file_path))

        self._wire_process(process, terminal)
        self._process = process
        process.start()

    def _build_args(self, file_path: str) -> List[str]:
        """Build frankiec CLI arguments for the current mode."""
        if self._mode == "run":
            return ["run", file_path]
        elif self._mode == "test":
            return ["test", file_path]
        elif self._mode == "check":
            return ["check", file_path]
        elif self._mode == "fmt":
            return ["fmt", "--write", file_path]
        elif self._mode == "build":
            return ["build", file_path]
        elif self._mode == "bundle":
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
            lambda _err: terminal.write(f"[error] {process.errorString()}")
        )

    def _forward_output(self, process: QProcess, terminal) -> None:
        data = bytes(process.readAllStandardOutput().data())
        if data:
            terminal.write(data.decode("utf-8", errors="replace").rstrip("\n"))

    def _forward_error(self, process: QProcess, terminal) -> None:
        data = bytes(process.readAllStandardError().data())
        if data:
            terminal.write(data.decode("utf-8", errors="replace").rstrip("\n"))

    def _on_finished(self, exit_code: int, terminal) -> None:
        terminal.write(f"\n[Process exited with code {exit_code}]")
        self._cleanup_temp_files()
        self._process = None

    def _stop_process(self) -> None:
        if self._process is not None:
            self._process.kill()
            self._process.waitForFinished(1000)
            self._process = None
        self._cleanup_temp_files()

    def _cleanup_temp_files(self) -> None:
        if self._temp_path is not None and self._temp_path.exists():
            self._temp_path.unlink(missing_ok=True)
        self._temp_path = None
