"""Plugin surface a language-specific IDE implements to hook into Base IDE.

To add a language: subclass LanguageProvider, then in MainWindow.__init__
replace `self.language_provider = PlainTextLanguageProvider()` with an
instance of your subclass.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, List, Optional

from PyQt6.QtGui import QSyntaxHighlighter, QTextDocument
from PyQt6.QtWidgets import QWidget

from app.themes import SyntaxColors

if TYPE_CHECKING:
    from app.terminal import TerminalPane


class LanguageProvider(ABC):
    """Base class for plugging a language into the Base IDE shell."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Display name, e.g. 'Python'. Shown as the editor's language label."""

    @property
    def file_extensions(self) -> List[str]:
        """File extensions this provider handles, e.g. ['.py']. Empty means no association."""
        return []

    # -- Auto-indent hooks (all optional; defaults disable the behavior) ----

    def indent_unit(self) -> str:
        """Whitespace inserted per indent level. Default: two spaces."""
        return "  "

    def indent_after_keywords(self) -> List[str]:
        """Keywords that, as the first word of a line, mean the *next* line
        should be indented one level deeper (e.g. block openers/continuations
        like `if`, `else`, `def`). Empty disables this check."""
        return []

    def indent_after_suffix_pattern(self) -> Optional[re.Pattern]:
        """Regex matched against the end of a stripped line — for block
        openers that appear at the end of a line rather than the start
        (e.g. Ruby-style trailing `do`). None disables this check."""
        return None

    def dedent_keywords(self) -> List[str]:
        """Keywords that, when they are the entire (trimmed) content typed
        so far on a line, dedent that line by one level relative to its
        current indent (e.g. `end`, `else`, `rescue`). Empty disables this
        behavior."""
        return []

    def create_highlighter(
        self, document: QTextDocument, syntax_colors: SyntaxColors
    ) -> Optional[QSyntaxHighlighter]:
        """Return a QSyntaxHighlighter attached to `document`, or None for plain text."""
        return None

    def create_toolbar_widget(self, parent: QWidget) -> Optional[QWidget]:
        """Return an optional widget added to the toolbar (e.g. a runtime/backend picker)."""
        return None

    @abstractmethod
    def run(self, source: str, terminal: "TerminalPane") -> None:
        """Execute `source` (the active editor's full text), writing output to `terminal`."""

    def run_mode(self, mode: str, source: str, terminal: "TerminalPane",
                 on_finished=None) -> bool:
        """Execute `source` in a named mode (e.g. 'run', 'test'). Providers
        without modes just run. Returns False if nothing was started;
        on_finished(exit_code) is called when the run ends, if supported."""
        self.run(source, terminal)
        return True

    def stop(self, terminal: Optional["TerminalPane"] = None) -> None:
        """Stop the running program, if the provider has one."""

    def handle_input(self, text: str, terminal: "TerminalPane") -> None:
        """Handle a line typed into the console's input field (e.g. forward to a REPL)."""
        terminal.write(f"> {text}")


class PlainTextLanguageProvider(LanguageProvider):
    """Default provider used by the unmodified skeleton: no execution, no highlighting."""

    @property
    def name(self) -> str:
        return "Plain Text"

    def run(self, source: str, terminal: "TerminalPane") -> None:
        terminal.write(source)
        terminal.write("\n[Execution placeholder: implement LanguageProvider.run() for your language]\n")
