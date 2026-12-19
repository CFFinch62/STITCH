"""Diagnostics panel for Stitch IDE.

Runs `frankiec check` on the current file and displays errors/warnings
in a clickable list that jumps to the offending line in the editor.
"""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

from app import frankie_cli
from PyQt6.QtCore import QProcess, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)



# Patterns to parse frankiec check output
#   ✗ file.fk:12 — Undefined function: 'greeet'
#   ⚠ file.fk:3  — Unused variable 'tmp' in function 'greet'
_ISSUE_RE = re.compile(
    r"[✗⚠]\s+([^:]+):(\d+)\s+—\s+(.*)"
)
_OK_RE = re.compile(
    r"\[Frankie\]\s+✓\s+(.*)"
)
# Lex/parse failures are printed as a boxed "Frankie Compile Error" block:
#   ║  [Parse Error] Line 2, Col 1: Expected RPAREN (got NEWLINE = None)
#   ║  File: file.fk
_COMPILE_ERROR_RE = re.compile(
    r"\[([A-Za-z ]*Error)\]\s+Line\s+(\d+)(?:,\s*Col\s+(\d+))?:\s*(.*)"
)
_COMPILE_FILE_RE = re.compile(r"║\s+File:\s+(.*)")


class DiagnosticsPanel(QWidget):
    """Panel displaying frankiec check results with clickable line references."""

    # Emitted when user clicks on a diagnostic: (file_path, line_number)
    goto_line = pyqtSignal(str, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._process: Optional[QProcess] = None
        self._current_file: Optional[str] = None
        self._output_buffer = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header bar
        header = QWidget()
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(6, 3, 6, 3)
        header_layout.setSpacing(6)

        self.label = QLabel("DIAGNOSTICS")
        self.label.setStyleSheet("font-weight: bold;")
        header_layout.addWidget(self.label)

        header_layout.addStretch()

        self.check_button = QPushButton("Check Now")
        self.check_button.setFixedHeight(24)
        self.check_button.clicked.connect(self._on_check_clicked)
        header_layout.addWidget(self.check_button)

        self.status_label = QLabel("")
        header_layout.addWidget(self.status_label)

        layout.addWidget(header)

        # Issue list
        self.issue_list = QListWidget()
        self.issue_list.setFont(QFont("JetBrains Mono", 10))
        self.issue_list.itemDoubleClicked.connect(self._on_item_clicked)
        layout.addWidget(self.issue_list, stretch=1)

    def check_file(self, file_path: str) -> None:
        """Run frankiec check on the given file."""
        if self._process is not None:
            self._process.kill()
            self._process.waitForFinished(500)

        self._current_file = file_path
        self._output_buffer = ""
        self.issue_list.clear()

        if not frankie_cli.is_available():
            self.status_label.setText("frankiec not found")
            self.issue_list.addItem(
                QListWidgetItem(f"🔴 {frankie_cli.NOT_FOUND_MESSAGE}")
            )
            return

        self.status_label.setText("Checking...")

        process = QProcess(self)
        frankie_cli.configure_process(process, ["check", file_path])

        process.readyReadStandardOutput.connect(
            lambda: self._collect_output(process)
        )
        process.readyReadStandardError.connect(
            lambda: self._collect_output_err(process)
        )
        process.finished.connect(self._on_check_finished)
        process.errorOccurred.connect(self._on_process_error)

        self._process = process
        process.start()

    def _collect_output(self, process: QProcess) -> None:
        data = bytes(process.readAllStandardOutput().data())
        if data:
            self._output_buffer += data.decode("utf-8", errors="replace")

    def _collect_output_err(self, process: QProcess) -> None:
        data = bytes(process.readAllStandardError().data())
        if data:
            self._output_buffer += data.decode("utf-8", errors="replace")

    def _on_process_error(self, error) -> None:
        if error == QProcess.ProcessError.FailedToStart:
            self._process = None
            self.issue_list.clear()
            self.status_label.setText("frankiec failed to start")
            self.issue_list.addItem(
                QListWidgetItem(f"🔴 {frankie_cli.NOT_FOUND_MESSAGE}")
            )

    def _on_check_finished(self, exit_code: int, _status=None) -> None:
        self._process = None
        self.issue_list.clear()

        lines = self._output_buffer.strip().split("\n")
        issue_count = 0
        pending_compile_item: Optional[QListWidgetItem] = None

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Strip ANSI codes
            clean = frankie_cli.strip_ansi(line)

            # Compile (lex/parse) error box — the message line comes first,
            # the "File:" line a couple of lines later.
            ce = _COMPILE_ERROR_RE.search(clean)
            if ce:
                kind, line_no, col, message = ce.groups()
                where = f"Line {line_no}" + (f", Col {col}" if col else "")
                item = QListWidgetItem(f"🔴 {where}: {kind} — {message}")
                item.setData(
                    Qt.ItemDataRole.UserRole,
                    (self._current_file or "", int(line_no)),
                )
                self.issue_list.addItem(item)
                pending_compile_item = item
                issue_count += 1
                continue

            cf = _COMPILE_FILE_RE.search(clean)
            if cf and pending_compile_item is not None:
                _old_file, line_no = pending_compile_item.data(
                    Qt.ItemDataRole.UserRole
                )
                pending_compile_item.setData(
                    Qt.ItemDataRole.UserRole, (cf.group(1).strip(), line_no)
                )
                pending_compile_item = None
                continue

            m = _ISSUE_RE.search(clean)
            if m:
                file_path, line_no, message = m.group(1), m.group(2), m.group(3)
                is_error = "✗" in line or "✗" in clean
                icon = "🔴" if is_error else "🟡"
                item = QListWidgetItem(f"{icon} Line {line_no}: {message}")
                item.setData(Qt.ItemDataRole.UserRole, (file_path.strip(), int(line_no)))
                self.issue_list.addItem(item)
                issue_count += 1
                continue

            ok = _OK_RE.search(clean)
            if ok:
                item = QListWidgetItem(f"✅ {ok.group(1)}")
                self.issue_list.addItem(item)

        if issue_count == 0 and exit_code == 0:
            self.status_label.setText("✅ No issues")
        elif issue_count > 0:
            self.status_label.setText(f"Found {issue_count} issue(s)")
        else:
            # Non-zero exit with nothing we could parse — show the raw
            # output rather than leaving the list empty.
            self.status_label.setText(f"Check exited with code {exit_code}")
            for line in lines:
                clean = frankie_cli.strip_ansi(line).rstrip()
                if clean.strip():
                    self.issue_list.addItem(QListWidgetItem(clean))

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        data = item.data(Qt.ItemDataRole.UserRole)
        if data is not None:
            file_path, line_no = data
            self.goto_line.emit(file_path, line_no)

    def _on_check_clicked(self) -> None:
        """Triggered by the Check Now button. Uses the current file."""
        if self._current_file:
            self.check_file(self._current_file)

    def set_current_file(self, file_path: Optional[str]) -> None:
        """Update the current file reference (called when tabs change)."""
        self._current_file = file_path

    def apply_theme(self, theme) -> None:
        self.setStyleSheet(
            f"QWidget {{ background-color: {theme.terminal_background}; "
            f"color: {theme.terminal_foreground}; }}"
            f"QLabel {{ background-color: {theme.panel_background}; "
            f"color: {theme.foreground}; }}"
            f"QListWidget {{ background-color: {theme.terminal_background}; "
            f"color: {theme.terminal_foreground}; "
            f"border: 1px solid {theme.panel_border}; }}"
            f"QPushButton {{ background-color: {theme.button_background}; "
            f"color: {theme.button_foreground}; "
            f"border: 1px solid {theme.input_border}; padding: 2px 8px; }}"
            f"QPushButton:hover {{ background-color: {theme.button_hover}; }}"
        )
