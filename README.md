# Base IDE

A lightweight, extensible PyQt6 IDE skeleton for building language-specific editors on top of a shared shell.

## Features
- Top menu bar (File, Edit, View, Theme)
- Toolbar
- Left file browser with navigation controls and bookmarks
- Tabbed editor area with line numbers, current-line highlight, and a syntax-highlighting hook
- Find/Replace dialog (Ctrl+F)
- Console/terminal panel, clearly labeled, with an input line wired to the active language provider
- Status bar with cursor position
- Generic open/save workflow with error dialogs on failure
- Window size, splitter layout, and theme persisted across restarts

## Run
```bash
cd /home/chuck/Dropbox/Programming/Languages_and_Code/Programming_Projects/Programming_Tools/IDES/Base_IDE
./run.sh
```
`run.sh` creates `venv/` and installs requirements automatically (via
`setup.sh`) on first run, then launches the app. Run `./setup.sh` directly
if you just want to (re)provision the environment without launching.

## Build a standalone binary
```bash
source venv/bin/activate
python build.py
```
Produces a self-contained app in `dist/<APP_NAME>/` via PyInstaller. When
forking this skeleton for a language IDE, update `APP_NAME` in `build.py`
and add `--add-data` entries for any icon/banner assets the fork bundles
(see LUNA/build.py for a worked example).

## Adding a language
Everything language-specific goes through `app/language.py`'s `LanguageProvider`
interface. To add a language:

1. Subclass `LanguageProvider` (see `PlainTextLanguageProvider` for the default, inert example):
   - `name` — display name shown as the editor's language label.
   - `file_extensions` — extensions this provider should be associated with.
   - `create_highlighter(document, syntax_colors)` — return a `QSyntaxHighlighter`.
     Subclass `RuleBasedHighlighter` in `app/syntax.py` for a quick regex-rule
     highlighter driven by the active theme's colors, or write your own.
   - `run(source, terminal)` — execute the active editor's contents (e.g. shell
     out to a compiler/interpreter) and write output via `terminal.write(...)`.
   - `handle_input(text, terminal)` — optional; handle a line typed into the
     console's input field (e.g. forward to a running REPL's stdin).
   - `create_toolbar_widget(parent)` — optional; return a `QWidget` appended to
     the toolbar (e.g. a runtime/backend picker when a language supports more
     than one interpreter or compiler — see BLADE/app/basic_language.py).
2. In `app/main_window.py`, replace `self.language_provider = PlainTextLanguageProvider()`
   with an instance of your subclass.

No other files need to change — the editor, terminal, and menus already call
through `self.language_provider` for execution, input handling, and highlighting.

`setup.sh` and `run.sh` need no changes when forking. In `build.py`, update
`APP_NAME` and add `--add-data` entries for any bundled icon/banner assets.

## Other extension points
- Expand the file browser with project management features such as new folders, rename, and delete.
- Add a preferences dialog for editor font size, tab width, etc.

## License
MIT — see [LICENSE](LICENSE).
