from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QSettings, Qt
from PyQt6.QtGui import QActionGroup, QKeySequence
from PyQt6.QtWidgets import (
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from app.editor import CodeEditor
from app.file_browser import FileBrowserWidget
from app.find_replace import FindReplaceDialog
from app.frankie_language import FrankieLanguageProvider
from app.language import LanguageProvider
from app.settings import SettingsManager
from app.settings_dialog import SettingsDialog
from app.terminal import TerminalPane
from app.themes import ThemeManager
from app.repl_widget import ReplWidget
from app.diagnostics_panel import DiagnosticsPanel
from app.stitch_manager import StitchManagerPanel
from app.doc_viewer import DocViewerPanel


class MainWindow(QMainWindow):
    """Stitch IDE — the Frankie Development Environment."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Stitch IDE")
        self.theme_manager = ThemeManager(self)
        self.language_provider: LanguageProvider = FrankieLanguageProvider()
        self._settings = QSettings("StitchIDE", "Stitch IDE")
        self.settings_manager = SettingsManager()
        self._setup_ui()
        self._setup_menus()
        self._setup_toolbar()
        self._setup_statusbar()
        self._setup_connections()
        self._apply_theme(self.theme_manager.current_theme_name())
        self._create_new_tab()
        self.resize(1400, 900)
        self._restore_window_state()

    def _setup_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(self.splitter)

        # Left panel: file browser + stitch manager (stacked vertically)
        self.left_splitter = QSplitter(Qt.Orientation.Vertical)

        self.file_browser = FileBrowserWidget(self)
        self.file_browser.setMinimumWidth(260)
        self.file_browser.request_open.connect(self._open_file_path)
        self.left_splitter.addWidget(self.file_browser)

        self.stitch_manager = StitchManagerPanel(self)
        self.stitch_manager.setMinimumHeight(150)
        self.left_splitter.addWidget(self.stitch_manager)
        self.left_splitter.setStretchFactor(0, 2)
        self.left_splitter.setStretchFactor(1, 1)

        self.splitter.addWidget(self.left_splitter)

        # Center + bottom: editor tabs + terminal/diagnostics/repl/docs
        self.content_splitter = QSplitter(Qt.Orientation.Vertical)
        self.content_splitter.setChildrenCollapsible(False)

        self.tabs = QTabWidget(self)
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.content_splitter.addWidget(self.tabs)

        # Bottom panel: tabbed terminal/diagnostics/repl/docs
        self.bottom_tabs = QTabWidget(self)
        self.bottom_tabs.setMinimumHeight(160)

        self.terminal = TerminalPane(self)
        self.terminal.apply_settings(self.settings_manager.settings.terminal)
        self.bottom_tabs.addTab(self.terminal, "Console")

        self.diagnostics = DiagnosticsPanel(self)
        self.diagnostics.goto_line.connect(self._goto_line)
        self.bottom_tabs.addTab(self.diagnostics, "Diagnostics")

        self.repl_widget = ReplWidget(self)
        self.bottom_tabs.addTab(self.repl_widget, "REPL")

        self.doc_viewer = DocViewerPanel(self)
        self.bottom_tabs.addTab(self.doc_viewer, "Docs")

        self.content_splitter.addWidget(self.bottom_tabs)

        self.splitter.addWidget(self.content_splitter)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)

        self.find_replace_dialog = FindReplaceDialog(self)

    def _setup_menus(self) -> None:
        menubar = self.menuBar()

        # ── File menu ────────────────────────────────────────────────
        file_menu = menubar.addMenu("&File")
        new_action = file_menu.addAction("&New")
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.triggered.connect(self._create_new_tab)

        open_action = file_menu.addAction("&Open...")
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self._open_file_dialog)

        save_action = file_menu.addAction("&Save")
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self._save_current_file)

        save_as_action = file_menu.addAction("Save &As...")
        save_as_action.setShortcut(QKeySequence.StandardKey.SaveAs)
        save_as_action.triggered.connect(self._save_current_file_as)

        file_menu.addSeparator()
        exit_action = file_menu.addAction("E&xit")
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)

        # ── Edit menu ────────────────────────────────────────────────
        edit_menu = menubar.addMenu("&Edit")

        undo_action = edit_menu.addAction("&Undo")
        undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        undo_action.triggered.connect(self._undo)

        redo_action = edit_menu.addAction("&Redo")
        redo_action.setShortcut(QKeySequence.StandardKey.Redo)
        redo_action.triggered.connect(self._redo)

        edit_menu.addSeparator()

        cut_action = edit_menu.addAction("Cu&t")
        cut_action.setShortcut(QKeySequence.StandardKey.Cut)
        cut_action.triggered.connect(self._cut)

        copy_action = edit_menu.addAction("&Copy")
        copy_action.setShortcut(QKeySequence.StandardKey.Copy)
        copy_action.triggered.connect(self._copy)

        paste_action = edit_menu.addAction("&Paste")
        paste_action.setShortcut(QKeySequence.StandardKey.Paste)
        paste_action.triggered.connect(self._paste)

        edit_menu.addSeparator()

        find_action = edit_menu.addAction("&Find / Replace...")
        find_action.setShortcut(QKeySequence.StandardKey.Find)
        find_action.triggered.connect(self._open_find_replace)

        edit_menu.addSeparator()

        indent_action = edit_menu.addAction("&Indent Selection")
        indent_action.setShortcut("Ctrl+]")
        indent_action.triggered.connect(self._indent_selection)

        dedent_action = edit_menu.addAction("&Dedent Selection")
        dedent_action.setShortcut("Ctrl+[")
        dedent_action.triggered.connect(self._dedent_selection)

        comment_action = edit_menu.addAction("Co&mment Selection")
        comment_action.setShortcut(QKeySequence("Ctrl+/"))
        comment_action.triggered.connect(self._comment_selection)

        edit_menu.addSeparator()

        prefs_action = edit_menu.addAction("&Preferences...")
        prefs_action.setShortcut("Ctrl+,")
        prefs_action.triggered.connect(self._show_preferences)

        # ── Frankie menu ─────────────────────────────────────────────
        frankie_menu = menubar.addMenu("F&rankie")

        run_action = frankie_menu.addAction("&Run")
        run_action.setShortcut(QKeySequence("Ctrl+R"))
        run_action.triggered.connect(self._run_code)

        test_action = frankie_menu.addAction("&Test")
        test_action.setShortcut(QKeySequence("Ctrl+T"))
        test_action.triggered.connect(self._run_test)

        check_action = frankie_menu.addAction("&Check (Lint)")
        check_action.setShortcut(QKeySequence("Ctrl+Shift+C"))
        check_action.triggered.connect(self._run_check)

        fmt_action = frankie_menu.addAction("&Format")
        fmt_action.setShortcut(QKeySequence("Ctrl+Shift+F"))
        fmt_action.triggered.connect(self._run_format)

        frankie_menu.addSeparator()

        build_action = frankie_menu.addAction("&Build to Python")
        build_action.setShortcut(QKeySequence("Ctrl+Shift+B"))
        build_action.triggered.connect(self._run_build)

        bundle_action = frankie_menu.addAction("B&undle (self-contained)")
        bundle_action.triggered.connect(self._run_bundle)

        frankie_menu.addSeparator()

        repl_action = frankie_menu.addAction("Open &REPL")
        repl_action.triggered.connect(self._show_repl)

        # ── View menu ────────────────────────────────────────────────
        view_menu = menubar.addMenu("&View")
        self.toggle_browser_action = view_menu.addAction("Toggle File Browser")
        self.toggle_browser_action.setCheckable(True)
        self.toggle_browser_action.setChecked(True)
        self.toggle_browser_action.toggled.connect(
            lambda v: self.left_splitter.setVisible(v)
        )

        self.toggle_bottom_action = view_menu.addAction("Toggle Bottom Panel")
        self.toggle_bottom_action.setCheckable(True)
        self.toggle_bottom_action.setChecked(True)
        self.toggle_bottom_action.toggled.connect(self.bottom_tabs.setVisible)

        view_menu.addSeparator()
        console_position_group = QActionGroup(self)
        console_position_group.setExclusive(True)
        self.console_below_action = view_menu.addAction("Bottom Panel Below")
        self.console_below_action.setCheckable(True)
        self.console_below_action.setChecked(True)
        console_position_group.addAction(self.console_below_action)
        self.console_below_action.triggered.connect(
            lambda c: self._set_console_position("bottom") if c else None
        )
        self.console_right_action = view_menu.addAction("Bottom Panel Right")
        self.console_right_action.setCheckable(True)
        console_position_group.addAction(self.console_right_action)
        self.console_right_action.triggered.connect(
            lambda c: self._set_console_position("right") if c else None
        )

        # ── Theme menu ───────────────────────────────────────────────
        theme_menu = menubar.addMenu("&Theme")
        self.theme_actions = {}
        previous_is_dark = None
        for theme_name in self.theme_manager.available_themes():
            is_dark = self.theme_manager.is_dark(theme_name)
            if previous_is_dark is not None and is_dark != previous_is_dark:
                theme_menu.addSeparator()
            previous_is_dark = is_dark

            action = theme_menu.addAction(self.theme_manager.theme_display_name(theme_name))
            action.setCheckable(True)
            action.triggered.connect(
                lambda checked, name=theme_name: self._set_theme(name)
            )
            self.theme_actions[theme_name] = action
        self._update_theme_menu_selection()

        # ── Help menu ────────────────────────────────────────────────
        help_menu = menubar.addMenu("&Help")
        about_action = help_menu.addAction("&About")
        about_action.triggered.connect(self._show_about)

        docs_action = help_menu.addAction("Frankie &Reference")
        docs_action.triggered.connect(self._show_docs)

    def _setup_toolbar(self) -> None:
        toolbar = QToolBar("Main")
        toolbar.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, toolbar)

        toolbar.addAction("New", self._create_new_tab)
        toolbar.addAction("Open", self._open_file_dialog)
        toolbar.addAction("Save", self._save_current_file)
        toolbar.addSeparator()
        toolbar.addAction("▶ Run", self._run_code)
        toolbar.addAction("🧪 Test", self._run_test)
        toolbar.addAction("🔍 Check", self._run_check)

        extra_widget = self.language_provider.create_toolbar_widget(toolbar)
        if extra_widget is not None:
            toolbar.addSeparator()
            toolbar.addWidget(extra_widget)

    def _setup_statusbar(self) -> None:
        self.status = QStatusBar(self)
        self.setStatusBar(self.status)
        self.status.showMessage("Ready")
        self.cursor_position_label = QLabel("")
        self.status.addPermanentWidget(self.cursor_position_label)
        self.version_label = QLabel("Frankie v1.19.0")
        self.status.addPermanentWidget(self.version_label)

    def _setup_connections(self) -> None:
        self.theme_manager.theme_changed.connect(self._apply_theme)
        self.terminal.command_entered.connect(self._on_terminal_command)

    # ── Tab management ────────────────────────────────────────────────────

    def _create_new_tab(self) -> None:
        editor = CodeEditor(self)
        self._apply_theme_to_widget(editor)
        editor.set_language_provider(self.language_provider)
        editor.apply_settings(self.settings_manager.settings.editor)
        editor.cursorPositionChanged.connect(self._update_cursor_position)
        editor.set_initial_text("# Start typing Frankie code here\n\n")
        index = self.tabs.addTab(editor, "untitled.fk")
        self.tabs.setCurrentIndex(index)
        self._update_title()

    def _current_editor(self) -> Optional[CodeEditor]:
        widget = self.tabs.currentWidget()
        return widget if isinstance(widget, CodeEditor) else None

    def _open_file_path(self, path: str) -> None:
        file_path = Path(path)
        if file_path.exists() and file_path.is_file():
            self._open_file(file_path)

    def _open_file_dialog(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open File", "",
            "Frankie Files (*.fk);;All Files (*)"
        )
        if path:
            self._open_file(Path(path))

    def _open_file(self, path: Path) -> None:
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if isinstance(editor, CodeEditor) and editor.file_path == path:
                self.tabs.setCurrentIndex(index)
                return
        editor = CodeEditor(self, file_path=path)
        self._apply_theme_to_widget(editor)
        editor.set_language_provider(self.language_provider)
        editor.apply_settings(self.settings_manager.settings.editor)
        editor.cursorPositionChanged.connect(self._update_cursor_position)
        try:
            editor.load_from_file(path)
        except OSError as exc:
            QMessageBox.critical(self, "Open File", f"Could not open {path}:\n{exc}")
            editor.deleteLater()
            return
        name = path.name or "untitled"
        self.tabs.addTab(editor, name)
        self.tabs.setCurrentIndex(self.tabs.count() - 1)
        self._update_title()

    def _save_current_file(self) -> None:
        editor = self._current_editor()
        if editor is None:
            return
        if editor.file_path is None:
            self._save_current_file_as()
            return
        try:
            editor.save_to_file(editor.file_path)
        except OSError as exc:
            QMessageBox.critical(
                self, "Save File", f"Could not save {editor.file_path}:\n{exc}"
            )
            return
        self.tabs.setTabText(self.tabs.currentIndex(), editor.file_path.name)
        self.status.showMessage(f"Saved {editor.file_path}")
        # Auto-check on save
        self._auto_check_on_save()

    def _save_current_file_as(self) -> None:
        editor = self._current_editor()
        if editor is None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save File", "",
            "Frankie Files (*.fk);;All Files (*)"
        )
        if not path:
            return
        try:
            editor.save_to_file(Path(path))
        except OSError as exc:
            QMessageBox.critical(self, "Save File", f"Could not save {path}:\n{exc}")
            return
        self.tabs.setTabText(self.tabs.currentIndex(), Path(path).name)
        self.status.showMessage(f"Saved {path}")

    def _close_tab(self, index: int) -> None:
        widget = self.tabs.widget(index)
        if widget is None:
            return
        if isinstance(widget, CodeEditor) and widget.is_dirty():
            reply = QMessageBox.question(
                self, "Unsaved changes", "Close this tab without saving?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        self.tabs.removeTab(index)
        widget.deleteLater()
        self._update_title()

    def _on_tab_changed(self, index: int) -> None:
        self._update_title()
        self._update_cursor_position()
        self.find_replace_dialog.set_editor(self._current_editor())
        # Update diagnostics panel with current file
        editor = self._current_editor()
        if editor and editor.file_path:
            self.diagnostics.set_current_file(str(editor.file_path))

    # ── Frankie execution actions ─────────────────────────────────────────

    def _run_code(self) -> None:
        editor = self._current_editor()
        if editor is None:
            return
        self.bottom_tabs.setCurrentWidget(self.terminal)
        self.terminal.write(f"\n> Run ({self.language_provider.name})")
        # Temporarily force run mode
        provider = self.language_provider
        old_mode = getattr(provider, '_mode', 'run')
        if hasattr(provider, '_mode'):
            provider._mode = 'run'
        provider.run(editor.toPlainText(), self.terminal)
        if hasattr(provider, '_mode'):
            provider._mode = old_mode
        self.status.showMessage("Running...")

    def _run_test(self) -> None:
        editor = self._current_editor()
        if editor is None:
            return
        self.bottom_tabs.setCurrentWidget(self.terminal)
        provider = self.language_provider
        old_mode = getattr(provider, '_mode', 'run')
        if hasattr(provider, '_mode'):
            provider._mode = 'test'
        provider.run(editor.toPlainText(), self.terminal)
        if hasattr(provider, '_mode'):
            provider._mode = old_mode

    def _run_check(self) -> None:
        editor = self._current_editor()
        if editor is None:
            return
        if editor.file_path:
            self.bottom_tabs.setCurrentWidget(self.diagnostics)
            self.diagnostics.check_file(str(editor.file_path))
        else:
            self.status.showMessage("Save file first to run check")

    def _run_format(self) -> None:
        editor = self._current_editor()
        if editor is None:
            return
        self.bottom_tabs.setCurrentWidget(self.terminal)
        provider = self.language_provider
        old_mode = getattr(provider, '_mode', 'run')
        if hasattr(provider, '_mode'):
            provider._mode = 'fmt'
        provider.run(editor.toPlainText(), self.terminal)
        if hasattr(provider, '_mode'):
            provider._mode = old_mode

    def _run_build(self) -> None:
        editor = self._current_editor()
        if editor is None:
            return
        self.bottom_tabs.setCurrentWidget(self.terminal)
        provider = self.language_provider
        old_mode = getattr(provider, '_mode', 'run')
        if hasattr(provider, '_mode'):
            provider._mode = 'build'
        provider.run(editor.toPlainText(), self.terminal)
        if hasattr(provider, '_mode'):
            provider._mode = old_mode

    def _run_bundle(self) -> None:
        editor = self._current_editor()
        if editor is None:
            return
        self.bottom_tabs.setCurrentWidget(self.terminal)
        provider = self.language_provider
        old_mode = getattr(provider, '_mode', 'run')
        if hasattr(provider, '_mode'):
            provider._mode = 'bundle'
        provider.run(editor.toPlainText(), self.terminal)
        if hasattr(provider, '_mode'):
            provider._mode = old_mode

    def _auto_check_on_save(self) -> None:
        """Auto-run check on save if file has .fk extension."""
        editor = self._current_editor()
        if editor and editor.file_path and str(editor.file_path).endswith(".fk"):
            self.diagnostics.check_file(str(editor.file_path))

    def _show_repl(self) -> None:
        self.bottom_tabs.setCurrentWidget(self.repl_widget)
        if not self.repl_widget.is_running():
            self.repl_widget.start()

    def _show_docs(self) -> None:
        self.bottom_tabs.setCurrentWidget(self.doc_viewer)

    def _goto_line(self, file_path: str, line_no: int) -> None:
        """Jump the editor cursor to a specific line (from diagnostics)."""
        editor = self._current_editor()
        if editor is None:
            return
        from PyQt6.QtGui import QTextCursor
        block = editor.document().findBlockByLineNumber(line_no - 1)
        if block.isValid():
            cursor = QTextCursor(block)
            editor.setTextCursor(cursor)
            editor.centerCursor()

    # ── UI helpers ────────────────────────────────────────────────────────

    def _update_cursor_position(self) -> None:
        editor = self._current_editor()
        if editor is None:
            self.cursor_position_label.setText("")
            return
        cursor = editor.textCursor()
        self.cursor_position_label.setText(
            f"Ln {cursor.blockNumber() + 1}, Col {cursor.columnNumber() + 1}"
        )

    def _open_find_replace(self) -> None:
        self.find_replace_dialog.open_for_editor(self._current_editor())

    def _undo(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.undo()

    def _redo(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.redo()

    def _cut(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.cut()

    def _copy(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.copy()

    def _paste(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.paste()

    def _indent_selection(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.indent_selection()

    def _dedent_selection(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.dedent_selection()

    def _comment_selection(self) -> None:
        editor = self._current_editor()
        if editor is not None:
            editor.comment_selection()

    def _show_preferences(self) -> None:
        dialog = SettingsDialog(self.settings_manager, self.theme_manager, self)
        dialog.settings_applied.connect(self._apply_settings_to_open_widgets)
        dialog.exec()

    def _apply_settings_to_open_widgets(self) -> None:
        editor_settings = self.settings_manager.settings.editor
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, CodeEditor):
                widget.apply_settings(editor_settings)
        self.terminal.apply_settings(self.settings_manager.settings.terminal)

    def _show_about(self) -> None:
        about_box = QMessageBox(self)
        about_box.setWindowTitle("About Stitch IDE")
        about_box.setTextFormat(Qt.TextFormat.RichText)
        about_box.setText(
            "<h3>Stitch IDE — Frankie Development Environment</h3>"
            "<p><b>Version 1.0.0</b></p>"
            "<p>A dedicated IDE for the Frankie programming language,<br>"
            "stitched together from Ruby • Python • R • Fortran.</p>"
            "<p>Built on the Base IDE framework.</p>"
            "<p>© 2026 Chuck Finch — Fragillidae Software</p>"
        )
        icon = self.windowIcon()
        if not icon.isNull():
            about_box.setIconPixmap(icon.pixmap(96, 96))
        about_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        about_box.exec()

    def _update_title(self) -> None:
        editor = self._current_editor()
        if editor is None:
            self.setWindowTitle("Stitch IDE")
            return
        path_text = editor.file_path.name if editor.file_path else "untitled"
        dirty = "*" if editor.is_dirty() else ""
        self.setWindowTitle(f"Stitch IDE — {path_text}{dirty}")

    def _set_theme(self, name: str) -> None:
        self.theme_manager.set_theme(name)
        self._update_theme_menu_selection()

    def _update_theme_menu_selection(self) -> None:
        current = self.theme_manager.current_theme_name()
        for theme_name, action in self.theme_actions.items():
            action.setChecked(theme_name == current)

    def _apply_theme(self, theme_name: str) -> None:
        self._apply_theme_to_widget(self)
        self._apply_theme_to_widget(self.centralWidget())
        self._apply_theme_to_widget(self.file_browser)
        self._apply_theme_to_widget(self.terminal)
        self._apply_theme_to_widget(self.repl_widget)
        self._apply_theme_to_widget(self.diagnostics)
        self._apply_theme_to_widget(self.stitch_manager)
        self._apply_theme_to_widget(self.doc_viewer)
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, CodeEditor):
                self._apply_theme_to_widget(widget)
        self._update_theme_menu_selection()

    def _apply_theme_to_widget(self, widget) -> None:
        self.theme_manager.apply_to_widget(widget)

    def _set_console_position(self, position: str) -> None:
        if position == "right":
            self.content_splitter.setOrientation(Qt.Orientation.Horizontal)
        else:
            self.content_splitter.setOrientation(Qt.Orientation.Vertical)
        if self.content_splitter.count() >= 2:
            self.content_splitter.setStretchFactor(0, 1)
            self.content_splitter.setStretchFactor(1, 0)

    def _on_terminal_command(self, text: str) -> None:
        self.language_provider.handle_input(text, self.terminal)

    def _restore_window_state(self) -> None:
        geometry = self._settings.value("window/geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)
        splitter_state = self._settings.value("window/splitter")
        if splitter_state is not None:
            self.splitter.restoreState(splitter_state)
        content_splitter_state = self._settings.value("window/content_splitter")
        if content_splitter_state is not None:
            self.content_splitter.restoreState(content_splitter_state)

    def _save_window_state(self) -> None:
        self._settings.setValue("window/geometry", self.saveGeometry())
        self._settings.setValue("window/splitter", self.splitter.saveState())
        self._settings.setValue(
            "window/content_splitter", self.content_splitter.saveState()
        )

    def closeEvent(self, event) -> None:
        # Stop REPL on close
        self.repl_widget.stop()
        for index in range(self.tabs.count()):
            widget = self.tabs.widget(index)
            if isinstance(widget, CodeEditor) and widget.is_dirty():
                self.tabs.setCurrentIndex(index)
                name = widget.file_path.name if widget.file_path else "untitled"
                reply = QMessageBox.question(
                    self, "Unsaved changes",
                    f"'{name}' has unsaved changes. Close anyway?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                )
                if reply != QMessageBox.StandardButton.Yes:
                    event.ignore()
                    return
        self._save_window_state()
        event.accept()
