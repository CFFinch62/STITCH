"""Documentation viewer for Stitch IDE.

Provides a read-only panel that displays Frankie language reference
documentation — keyword reference, stdlib functions, and file-level
doc-comment output from `frankiec docs`.
"""

from __future__ import annotations

import os
import shutil
from typing import Optional

from PyQt6.QtCore import QProcess
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


def _find_frankiec() -> str:
    which = shutil.which("frankiec")
    if which:
        return which
    known = os.path.expanduser(
        "~/Dropbox/Programming/Languages_and_Code/Programming_Projects/"
        "Programming_Tools/LANGUAGES/Frankie/frankiec.py"
    )
    if os.path.exists(known):
        return known
    return "frankiec"


# Quick reference content (embedded so it works without network)
QUICK_REFERENCE = """\
╔══════════════════════════════════════════════════════════════╗
║              Frankie Language Quick Reference                ║
╚══════════════════════════════════════════════════════════════╝

─── Variables & Types ───────────────────────────────────────────
  x = 42              Integer
  pi = 3.14           Float
  name = "Frankie"    String (interpolation: "Hello, #{name}")
  flag = true         Boolean (true / false)
  nothing = nil       Nil
  v = [1, 2, 3]       Vector
  h = {a: 1, b: 2}   Hash

─── Control Flow ────────────────────────────────────────────────
  if x > 10              unless logged_in
    puts "big"             puts "log in"
  elsif x == 10          end
    puts "ten"
  else                   case score
    puts "small"         when 90..100
  end                      puts "A"
                         else
  while x > 0              puts "other"
    x -= 1               end
  end

─── Functions ───────────────────────────────────────────────────
  def greet(name)
    return "Hello, #{name}!"
  end

  def connect(host, port: 5432, ssl: true)
    puts "#{host}:#{port}"
  end

─── Iterators ───────────────────────────────────────────────────
  5.times do |i|           [1,2,3].each do |x|
    puts i                   puts x
  end                      end

  squares = [1,2,3].map do |x|
    x ** 2
  end

  evens = [1,2,3,4].select do |x|
    x % 2 == 0
  end

─── Pipe Operator ───────────────────────────────────────────────
  data |> sum |> puts        # chain functions left-to-right

─── Error Handling ──────────────────────────────────────────────
  begin                    raise "error message"
    risky_operation()
  rescue TypeError e       raise "bad" if x < 0
    puts "Type: #{e}"
  rescue e
    puts "Other: #{e}"
  ensure
    puts "cleanup"
  end

─── File I/O ────────────────────────────────────────────────────
  file_write("out.txt", "hello")
  text = file_read("in.txt")
  lines = file_lines("data.txt")

─── Testing ─────────────────────────────────────────────────────
  assert_eq(1 + 1, 2, "addition works")
  assert_true(x > 0)
  assert_nil(missing_val)
  assert_raises("error") do
    raise "error"
  end

─── Web Server ──────────────────────────────────────────────────
  app = web_app()
  app.get("/") do |req|
    response("Hello!")
  end
  app.run(3000)

─── Stitches (Packages) ────────────────────────────────────────
  stitch "frankiecolor"
  stitch "frankietable"

─── CLI Commands ────────────────────────────────────────────────
  frankiec run <file>          Run a program
  frankiec test [file]         Run tests
  frankiec check <file>        Lint / static analysis
  frankiec fmt --write <file>  Auto-format
  frankiec build <file>        Compile to Python
  frankiec bundle <file>       Bundle into self-contained .py
  frankiec repl                Interactive REPL
  frankiec docs <file>         Generate documentation
  frankiec stitch install <n>  Install a stitch package
  frankiec lsp                 Start language server
"""


class DocViewerPanel(QWidget):
    """Documentation viewer panel."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._process: Optional[QProcess] = None
        self._frankiec = _find_frankiec()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(6, 3, 6, 3)
        header_layout.setSpacing(6)

        self.label = QLabel("DOCUMENTATION")
        self.label.setStyleSheet("font-weight: bold;")
        header_layout.addWidget(self.label)

        header_layout.addStretch()

        self.topic_combo = QComboBox()
        self.topic_combo.addItem("Quick Reference", "quick_ref")
        self.topic_combo.addItem("Current File Docs", "file_docs")
        self.topic_combo.currentIndexChanged.connect(self._on_topic_changed)
        header_layout.addWidget(self.topic_combo)

        layout.addWidget(header)

        # Content area
        self.content = QPlainTextEdit()
        self.content.setReadOnly(True)
        self.content.setFont(QFont("JetBrains Mono", 10))
        self.content.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        layout.addWidget(self.content, stretch=1)

        # Start with quick reference
        self.content.setPlainText(QUICK_REFERENCE)

    def _on_topic_changed(self, index: int) -> None:
        topic = self.topic_combo.itemData(index)
        if topic == "quick_ref":
            self.content.setPlainText(QUICK_REFERENCE)
        elif topic == "file_docs":
            self._generate_file_docs()

    def _generate_file_docs(self) -> None:
        """Run frankiec docs on the current file."""
        file_path = self._get_current_file()
        if not file_path:
            self.content.setPlainText(
                "[No .fk file open — save a file first to generate docs]"
            )
            return

        self._output_buffer = ""
        self.content.setPlainText("[Generating documentation...]")

        process = QProcess(self)
        if self._frankiec.endswith(".py"):
            process.setProgram("python3")
            process.setArguments([self._frankiec, "docs", file_path])
        else:
            process.setProgram(self._frankiec)
            process.setArguments(["docs", file_path])

        process.readyReadStandardOutput.connect(
            lambda: self._collect(process)
        )
        process.readyReadStandardError.connect(
            lambda: self._collect_err(process)
        )
        process.finished.connect(self._on_docs_finished)
        self._process = process
        process.start()

    def _collect(self, process: QProcess) -> None:
        data = bytes(process.readAllStandardOutput().data())
        if data:
            self._output_buffer += data.decode("utf-8", errors="replace")

    def _collect_err(self, process: QProcess) -> None:
        data = bytes(process.readAllStandardError().data())
        if data:
            self._output_buffer += data.decode("utf-8", errors="replace")

    def _on_docs_finished(self, exit_code: int) -> None:
        self._process = None
        if self._output_buffer.strip():
            self.content.setPlainText(self._output_buffer)
        else:
            self.content.setPlainText(
                "[No ## doc-comments found in this file.\n"
                " Use ## above def to add documentation:\n\n"
                "  ## Greet a user by name.\n"
                "  ## @param name String — the user's name\n"
                "  ## @return String — the greeting\n"
                "  def greet(name)\n"
                '    return "Hello, #{name}!"\n'
                "  end]"
            )

    def _get_current_file(self) -> Optional[str]:
        """Try to get current file path from the main window."""
        try:
            w = self.parent()
            while w is not None:
                if hasattr(w, '_current_editor'):
                    editor = w._current_editor()
                    if editor and editor.file_path:
                        return str(editor.file_path)
                    return None
                w = w.parent()
        except Exception:
            pass
        return None

    def apply_theme(self, theme) -> None:
        self.setStyleSheet(
            f"QWidget {{ background-color: {theme.terminal_background}; "
            f"color: {theme.terminal_foreground}; }}"
            f"QLabel {{ background-color: {theme.panel_background}; "
            f"color: {theme.foreground}; }}"
            f"QPlainTextEdit {{ background-color: {theme.terminal_background}; "
            f"color: {theme.terminal_foreground}; "
            f"border: 1px solid {theme.panel_border}; }}"
            f"QComboBox {{ background-color: {theme.button_background}; "
            f"color: {theme.button_foreground}; "
            f"border: 1px solid {theme.input_border}; padding: 2px 4px; }}"
        )
