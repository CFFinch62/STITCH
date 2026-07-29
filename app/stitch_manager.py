"""Stitch package manager panel for Stitch IDE.

Lists installed stitches, shows registry availability, and provides
one-click install/update/verify via frankiec stitch subcommands.
"""

from __future__ import annotations

import os
import shutil
from typing import Optional

from PyQt6.QtCore import QProcess, Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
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


class StitchManagerPanel(QWidget):
    """Panel for managing Frankie stitches (packages)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._process: Optional[QProcess] = None
        self._frankiec = _find_frankiec()
        self._output_buffer = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header
        self.label = QLabel("STITCH MANAGER")
        self.label.setContentsMargins(6, 3, 6, 3)
        self.label.setStyleSheet("font-weight: bold;")
        layout.addWidget(self.label)

        # Action buttons
        btn_bar = QWidget()
        btn_layout = QHBoxLayout(btn_bar)
        btn_layout.setContentsMargins(6, 4, 6, 4)
        btn_layout.setSpacing(4)

        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh_list)
        btn_layout.addWidget(self.refresh_btn)

        self.verify_btn = QPushButton("Verify")
        self.verify_btn.clicked.connect(self._verify)
        btn_layout.addWidget(self.verify_btn)

        self.update_btn = QPushButton("Update All")
        self.update_btn.clicked.connect(self._update_all)
        btn_layout.addWidget(self.update_btn)

        btn_layout.addStretch()
        layout.addWidget(btn_bar)

        # Install bar
        install_bar = QWidget()
        install_layout = QHBoxLayout(install_bar)
        install_layout.setContentsMargins(6, 2, 6, 4)
        install_layout.setSpacing(4)

        self.install_input = QLineEdit()
        self.install_input.setPlaceholderText("stitch name or URL...")
        self.install_input.setMinimumHeight(28)
        self.install_input.returnPressed.connect(self._install_from_input)
        install_layout.addWidget(self.install_input, stretch=1)

        self.install_btn = QPushButton("Install")
        self.install_btn.clicked.connect(self._install_from_input)
        install_layout.addWidget(self.install_btn)

        layout.addWidget(install_bar)

        # Stitch list
        self.stitch_list = QListWidget()
        self.stitch_list.setFont(QFont("JetBrains Mono", 10))
        layout.addWidget(self.stitch_list, stretch=1)

        # Output area
        self.status_label = QLabel("")
        self.status_label.setContentsMargins(6, 3, 6, 3)
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

    def refresh_list(self) -> None:
        """Run `frankiec stitch list` and populate the list widget."""
        self._run_command(["stitch", "list"], callback=self._parse_list_output)

    def _verify(self) -> None:
        """Run `frankiec stitch verify`."""
        self._run_command(["stitch", "verify"], callback=self._show_output)

    def _update_all(self) -> None:
        """Run `frankiec stitch update`."""
        self._run_command(["stitch", "update"], callback=self._show_output)

    def _install_from_input(self) -> None:
        """Install a stitch by name or URL from the input field."""
        name = self.install_input.text().strip()
        if not name:
            return
        self.install_input.clear()
        self._run_command(
            ["stitch", "install", name], callback=self._on_install_finished
        )

    def _run_command(self, args, callback=None) -> None:
        """Run a frankiec command and collect output."""
        if self._process is not None:
            self._process.kill()
            self._process.waitForFinished(500)

        self._output_buffer = ""
        self._callback = callback
        self.status_label.setText("Running...")

        process = QProcess(self)
        if self._frankiec.endswith(".py"):
            process.setProgram("python3")
            process.setArguments([self._frankiec] + args)
        else:
            process.setProgram(self._frankiec)
            process.setArguments(args)

        process.readyReadStandardOutput.connect(
            lambda: self._collect(process, stdout=True)
        )
        process.readyReadStandardError.connect(
            lambda: self._collect(process, stdout=False)
        )
        process.finished.connect(self._on_finished)

        self._process = process
        process.start()

    def _collect(self, process: QProcess, stdout: bool) -> None:
        if stdout:
            data = bytes(process.readAllStandardOutput().data())
        else:
            data = bytes(process.readAllStandardError().data())
        if data:
            self._output_buffer += data.decode("utf-8", errors="replace")

    def _on_finished(self, exit_code: int) -> None:
        self._process = None
        if self._callback:
            self._callback(self._output_buffer, exit_code)

    def _parse_list_output(self, output: str, exit_code: int) -> None:
        """Parse `frankiec stitch list` output into the list widget."""
        self.stitch_list.clear()
        import re
        # Strip ANSI codes
        clean = re.sub(r"\033\[[0-9;]*m", "", output)

        current_section = ""
        for line in clean.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            if "project" in line.lower() or "global" in line.lower():
                current_section = line.strip().rstrip(":")
                item = QListWidgetItem(f"── {current_section} ──")
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
                self.stitch_list.addItem(item)
            elif "available" in line.lower() and "registry" in line.lower():
                current_section = "Available in Registry"
                item = QListWidgetItem(f"── {current_section} ──")
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
                self.stitch_list.addItem(item)
            elif line.startswith("🧵") or line.startswith("⬇"):
                name = line.lstrip("🧵⬇ ").strip()
                icon = "🧵" if "🧵" in line else "⬇"
                self.stitch_list.addItem(QListWidgetItem(f"  {icon}  {name}"))
            elif "No stitches" in line:
                self.stitch_list.addItem(QListWidgetItem("  (none installed)"))

        self.status_label.setText("List refreshed")

    def _show_output(self, output: str, exit_code: int) -> None:
        """Show raw command output in the status label."""
        import re
        clean = re.sub(r"\033\[[0-9;]*m", "", output).strip()
        # Show last few lines
        lines = clean.split("\n")
        display = "\n".join(lines[-4:]) if len(lines) > 4 else clean
        self.status_label.setText(display)

    def _on_install_finished(self, output: str, exit_code: int) -> None:
        self._show_output(output, exit_code)
        # Auto-refresh the list after install
        self.refresh_list()

    def apply_theme(self, theme) -> None:
        self.setStyleSheet(
            f"QWidget {{ background-color: {theme.terminal_background}; "
            f"color: {theme.terminal_foreground}; }}"
            f"QLabel {{ background-color: {theme.panel_background}; "
            f"color: {theme.foreground}; }}"
            f"QListWidget {{ background-color: {theme.terminal_background}; "
            f"color: {theme.terminal_foreground}; "
            f"border: 1px solid {theme.panel_border}; }}"
            f"QLineEdit {{ background-color: {theme.input_background}; "
            f"color: {theme.terminal_foreground}; "
            f"border: 1px solid {theme.input_border}; }}"
            f"QPushButton {{ background-color: {theme.button_background}; "
            f"color: {theme.button_foreground}; "
            f"border: 1px solid {theme.input_border}; padding: 2px 8px; }}"
            f"QPushButton:hover {{ background-color: {theme.button_hover}; }}"
        )
