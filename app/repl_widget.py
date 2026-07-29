"""Interactive Frankie REPL widget for Stitch IDE.

Spawns `frankiec repl --no-banner` as a persistent QProcess and provides
a terminal-like interface with input history.
"""

from __future__ import annotations

import os
import shutil
from typing import List, Optional

from PyQt6.QtCore import QProcess, Qt
from PyQt6.QtGui import QColor, QFont, QKeyEvent
from PyQt6.QtWidgets import (
    QLabel,
    QLineEdit,
    QPlainTextEdit,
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


class ReplInputLine(QLineEdit):
    """QLineEdit with Up/Down history navigation."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._history: List[str] = []
        self._history_index = -1

    def add_to_history(self, text: str) -> None:
        if text and (not self._history or self._history[-1] != text):
            self._history.append(text)
        self._history_index = -1

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Up:
            if self._history:
                if self._history_index == -1:
                    self._history_index = len(self._history) - 1
                elif self._history_index > 0:
                    self._history_index -= 1
                self.setText(self._history[self._history_index])
            return
        elif event.key() == Qt.Key.Key_Down:
            if self._history_index != -1:
                if self._history_index < len(self._history) - 1:
                    self._history_index += 1
                    self.setText(self._history[self._history_index])
                else:
                    self._history_index = -1
                    self.clear()
            return
        super().keyPressEvent(event)


class ReplWidget(QWidget):
    """Interactive REPL panel for Frankie."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._process: Optional[QProcess] = None
        self._frankiec = _find_frankiec()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.label = QLabel("FRANKIE REPL")
        self.label.setContentsMargins(6, 3, 6, 3)
        layout.addWidget(self.label)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.output.setFont(QFont("JetBrains Mono", 10))
        layout.addWidget(self.output, stretch=1)

        self.input_line = ReplInputLine()
        self.input_line.setPlaceholderText("frankie> type expression...")
        self.input_line.setMinimumHeight(32)
        self.input_line.setFont(QFont("JetBrains Mono", 10))
        self.input_line.returnPressed.connect(self._on_return_pressed)
        layout.addWidget(self.input_line)

    def start(self) -> None:
        """Start the REPL process."""
        self.stop()
        self.output.clear()
        self.output.appendPlainText("[Starting Frankie REPL...]")

        process = QProcess(self)
        if self._frankiec.endswith(".py"):
            process.setProgram("python3")
            process.setArguments([self._frankiec, "repl", "--no-banner"])
        else:
            process.setProgram(self._frankiec)
            process.setArguments(["repl", "--no-banner"])

        process.readyReadStandardOutput.connect(self._on_stdout)
        process.readyReadStandardError.connect(self._on_stderr)
        process.finished.connect(self._on_finished)
        process.errorOccurred.connect(
            lambda _: self.output.appendPlainText(
                f"[REPL error: {process.errorString()}]"
            )
        )

        self._process = process
        process.start()

    def stop(self) -> None:
        """Stop the running REPL process."""
        if self._process is not None:
            self._process.kill()
            self._process.waitForFinished(1000)
            self._process = None

    def is_running(self) -> bool:
        return (
            self._process is not None
            and self._process.state() == QProcess.ProcessState.Running
        )

    def _on_return_pressed(self) -> None:
        text = self.input_line.text()
        if not text:
            return
        self.input_line.add_to_history(text)
        self.input_line.clear()

        if not self.is_running():
            self.start()
            # Send after a small delay to let the REPL boot
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(300, lambda: self._send_input(text))
        else:
            self._send_input(text)

    def _send_input(self, text: str) -> None:
        if self.is_running():
            self.output.appendPlainText(f"fk> {text}")
            self._process.write((text + "\n").encode("utf-8"))

    def _on_stdout(self) -> None:
        data = bytes(self._process.readAllStandardOutput().data())
        if data:
            text = data.decode("utf-8", errors="replace").rstrip("\n")
            # repl.py's actual prompts (repl.py:332-333) are "fk> " and the
            # continuation prompt "... " — not "frankie> " as originally
            # assumed here.
            for line in text.split("\n"):
                cleaned = line.replace("fk> ", "").replace("... ", "")
                if cleaned.strip():
                    self.output.appendPlainText(cleaned)

    def _on_stderr(self) -> None:
        data = bytes(self._process.readAllStandardError().data())
        if data:
            self.output.appendPlainText(
                data.decode("utf-8", errors="replace").rstrip("\n")
            )

    def _on_finished(self, exit_code: int) -> None:
        self.output.appendPlainText(f"[REPL exited with code {exit_code}]")
        self._process = None

    def apply_theme(self, theme) -> None:
        self.setStyleSheet(
            f"QWidget {{ background-color: {theme.terminal_background}; "
            f"color: {theme.terminal_foreground}; }}"
            f"QLabel {{ background-color: {theme.panel_background}; "
            f"color: {theme.foreground}; "
            f"border-bottom: 1px solid {theme.panel_border}; font-weight: bold; }}"
            f"QLineEdit, QPlainTextEdit {{ background-color: {theme.terminal_background}; "
            f"color: {theme.terminal_foreground}; "
            f"border: 1px solid {theme.panel_border}; }}"
        )
        palette = self.output.palette()
        palette.setColor(
            self.output.backgroundRole(), QColor(theme.terminal_background)
        )
        palette.setColor(
            self.output.foregroundRole(), QColor(theme.terminal_foreground)
        )
        self.output.setPalette(palette)
        self.input_line.setPalette(palette)
