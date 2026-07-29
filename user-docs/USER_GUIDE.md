# Stitch IDE — User Guide

A complete walkthrough of Stitch IDE, the dedicated development environment
for the Frankie programming language. For a quick feature summary and
install instructions, see [README.md](README.md); this document goes deeper
into how each part of the IDE actually works.

## Table of Contents

1. [Getting Started](#getting-started)
2. [Interface Tour](#interface-tour)
3. [Working with Files](#working-with-files)
4. [Running Frankie Code](#running-frankie-code)
5. [Editor Features](#editor-features)
6. [Diagnostics Panel](#diagnostics-panel)
7. [The REPL](#the-repl)
8. [Stitch Manager](#stitch-manager)
9. [Documentation Viewer](#documentation-viewer)
10. [Themes](#themes)
11. [Keyboard Shortcuts](#keyboard-shortcuts)
12. [Configuring the Frankie Path](#configuring-the-frankie-path)
13. [Building a Standalone Binary](#building-a-standalone-binary)
14. [Troubleshooting](#troubleshooting)
15. [Known Limitations](#known-limitations)

---

## Getting Started

```bash
cd "IDE_Suite 2/STITCH"
./run.sh
```

The first run calls `setup.sh` automatically, which creates a `venv/`
virtual environment and installs PyQt6 from `requirements.txt`. Subsequent
runs just activate the existing venv and launch `main.py`.

When Stitch opens, it starts with one blank `untitled.fk` tab. The
`examples/` folder ships with a few small Frankie programs
(`hello.fk`, `fizzbuzz.fk`, `fibonacci.fk`, `calculator.fk`, `test_v119.fk`)
you can open right away with **File → Open…** to try the IDE out without
writing anything yourself.

## Interface Tour

The main window is split into four regions:

- **Left panel** — the file browser on top, the Stitch Manager panel below
  it (drag the splitter between them to resize).
- **Center** — the tabbed code editor.
- **Bottom panel** — four tabs: **Console**, **Diagnostics**, **REPL**, and
  **Docs**. Toggle it with **View → Toggle Bottom Panel**, and switch its
  position with **View → Bottom Panel Below/Right**.
- **Menu bar & toolbar** — File, Edit, Frankie, View, Theme, and Help menus;
  a toolbar with New/Open/Save, Run/Test/Check buttons, and the execution
  mode selector.
- **Status bar** — current cursor position (`Ln X, Col Y`) and the Frankie
  version label.

### File Browser (left, top)

A tree view rooted at your home directory by default, with:
- **← → ↑ ⌂ ⟳** navigation buttons (back / forward / up / home / refresh)
- A path bar you can type into directly
- A **★** button to bookmark the current folder — bookmarks persist across
  restarts (`~/.base_ide/bookmarks.json`) and appear in the list above the
  tree; right-click a bookmark to remove it
- Double-clicking a file opens it in a new editor tab; double-clicking a
  folder navigates into it

### Stitch Manager (left, bottom)

See [Stitch Manager](#stitch-manager) below.

## Working with Files

Standard shortcuts apply: **Ctrl+N** new tab, **Ctrl+O** open, **Ctrl+S**
save, **Ctrl+Shift+S** save as. Tabs show a `*` after the filename when
there are unsaved changes, and closing a dirty tab (or quitting the app
with any dirty tabs open) prompts for confirmation. Saving a `.fk` file
automatically triggers a background `frankiec check` — see
[Diagnostics Panel](#diagnostics-panel).

## Running Frankie Code

Stitch drives the real `frankiec` command-line tool via `QProcess` — output
streams live into the **Console** tab exactly as it would in a terminal,
including support for programs that call `input()` (type into the console's
input line and press Enter to send it to the running process's stdin). A
**Clear** button in the Console tab's own header wipes its output.

There are six execution modes, selectable from the **Frankie** menu, the
toolbar's mode dropdown, or their keyboard shortcuts:

| Mode | What it runs | Shortcut |
|---|---|---|
| **Run** | `frankiec run <file>` | Ctrl+R |
| **Test** | `frankiec test <file>` | Ctrl+T |
| **Check** | `frankiec check <file>` (results go to the **Diagnostics** tab, not the Console) | Ctrl+Shift+C |
| **Format** | `frankiec fmt --write <file>` | Ctrl+Shift+F |
| **Build** | `frankiec build <file>` (compiles to a `.py` file next to it) | Ctrl+Shift+B |
| **Bundle** | `frankiec bundle <file>` (self-contained `.py` with the stdlib inlined) | — |

The toolbar's mode dropdown remembers your last choice across restarts. The
Frankie-menu actions (and their shortcuts) temporarily override whatever
mode is selected, run once, then restore the dropdown's mode — so using
Ctrl+R never permanently changes what "Run" button does next.

**If the current tab has never been saved**, Stitch writes its contents to
a temporary `.fk` file before running it (and cleans the temp file up once
the process exits), so you can try things out without saving first. Check
mode is the one exception — it requires a saved file, since diagnostics are
tied to a real path.

## Editor Features

### Syntax Highlighting

Full highlighting for Frankie's keywords (`def`, `if`, `unless`, `case`,
`do`/`end`, etc.), the ~80 built-in stdlib functions (`sum`, `file_read`,
`http_get`, `assert_eq`, and so on), string interpolation (`#{...}`),
heredocs, symbols, numbers (including `1_250_000` and `2.5e-3`), comments,
and every Frankie operator including the pipe (`|>`) and range (`..`/`...`)
operators.

### Auto-Indent / Auto-Dedent

Press Enter after a line starting with `def`, `if`, `elsif`, `else`,
`unless`, `while`, `until`, `for`, `case`, `when`, `begin`, `rescue`,
`ensure`, `record`, `enum`, `test`, `benchmark`, or `loop` — or after a line
ending in a trailing `do` (with or without `|block params|`, e.g.
`.each do |x|`) — and the next line is indented one level (two spaces)
deeper automatically.

Lines starting with `end`, `else`, `elsif`, `when`, `rescue`, or `ensure`
dedent themselves back one level the moment you press Enter after them —
even when they carry extra content, like `rescue e` or `when 90..100`.

```
if choice == 1
  puts "one"
elsif choice == 2      # ← dedented automatically to match `if`
  puts "two"
else
  puts "other"
end                    # ← dedented automatically to match `if`
```

> **Note:** the dedent check runs when you press Enter, not while you're
> still typing the keyword — this is deliberate. An earlier design checked
> every keystroke and caused a real bug where typing an identifier like
> `elsewhere_var` would falsely dedent the instant `else` was typed. Because
> the check now waits for Enter and matches on the whole first *word* of the
> finished line, ordinary identifiers are never affected. One consequence:
> if `end` (or `else`, etc.) is the very last line in your file and you
> never press Enter after it, it won't be auto-dedented — press Enter once
> (even just to add a trailing blank line) to trigger it.

### Comment Toggling

**Ctrl+/** toggles `#` comments on the current line (or every line in the
current selection). If every selected line is already commented, it
uncomments them all; otherwise it comments them all.

### Find / Replace

**Ctrl+F** opens a non-modal Find/Replace dialog: Find Next/Previous with
optional case-sensitivity, Replace, and Replace All (which reports how many
occurrences it replaced in the status bar).

### Line Numbers & Current Line

The gutter shows line numbers, and the line your cursor is on is
highlighted across its full width.

## Diagnostics Panel

Runs `frankiec check` on the current file — either automatically every
time you save a `.fk` file, or on demand via **Frankie → Check (Lint)**
(Ctrl+Shift+C) or the panel's own **Check Now** button.

Results appear as a list: 🔴 for errors, 🟡 for warnings, ✅ when the file
is clean. **Double-click any issue to jump straight to that line** in the
editor.

## The REPL

**Frankie → Open REPL** switches to the REPL tab and starts a persistent
`frankiec repl --no-banner` session (or type directly into the input line —
it starts the REPL automatically on your first Enter if it isn't already
running). Use **↑ / ↓** to navigate through your input history. The REPL
process is stopped automatically when you close the IDE.

## Stitch Manager

The panel in the bottom-left manages Frankie's package system ("stitches"):

- **Refresh** — lists stitches installed in `./stitches` (project-local) and
  `~/.frankie/stitches` (global), plus what's available in the registry
  (network access required for the registry portion; local listing still
  works offline)
- **Verify** — checks installed stitches against `stitch.lock`'s SHA-256
  hashes, flagging missing or locally-modified packages
- **Update All** — updates every stitch currently pinned in `stitch.lock`
- **Install** — type a stitch name (or a raw URL) into the input field and
  press Enter or click **Install**; the list refreshes automatically
  afterward

## Documentation Viewer

The **Docs** tab has two modes, switchable from its dropdown:

- **Quick Reference** — an embedded, offline cheat-sheet covering Frankie's
  syntax: variables/types, control flow, functions, iterators, the pipe
  operator, error handling, file I/O, testing, the web server DSL, stitches,
  and the full CLI command list
- **Current File Docs** — runs `frankiec docs` on the active file and shows
  its `##`-comment documentation output (requires a saved file)

## Themes

The **Theme** menu lists 16 themes, grouped by a separator into dark and
light halves:

- **Dark** (10): Dark, Grey, Solarized Dark, High Contrast, Dracula, Nord,
  One Dark, Monokai, Gruvbox Dark, Tokyo Night
- **Light** (6): Light, Solarized Light, GitHub Light, One Light, Gruvbox
  Light, Nord Light

Most of these reproduce well-known editor color schemes (Dracula, Nord,
One Dark/Light, Monokai, Gruvbox, GitHub) so the syntax-highlighting colors
should look familiar if you've used them elsewhere. The active theme
applies to every panel (editor, console, diagnostics, REPL, stitch manager,
docs) and is remembered across restarts.

## Keyboard Shortcuts

| Action | Shortcut |
|---|---|
| New tab | Ctrl+N |
| Open file | Ctrl+O |
| Save | Ctrl+S |
| Save As | Ctrl+Shift+S |
| Find / Replace | Ctrl+F |
| Toggle Comment | Ctrl+/ |
| Run | Ctrl+R |
| Test | Ctrl+T |
| Check (Lint) | Ctrl+Shift+C |
| Format | Ctrl+Shift+F |
| Build to Python | Ctrl+Shift+B |
| Bundle, Open REPL | menu only (no shortcut) |
| Quit | Ctrl+Q |

## Configuring the Frankie Path

Stitch needs to find `frankiec` (the Frankie compiler/CLI) to do anything.
It looks in this order:

1. `frankiec` on your system `PATH` (e.g. if you ran Frankie's own
   `install.py`)
2. A hardcoded fallback path to the Frankie repo used during this project's
   development
3. If neither exists, it falls back to the bare string `"frankiec"`, which
   will fail to launch with a "No such file or directory" error in the
   console

If you've moved the Frankie repo or are running Stitch on a different
machine, option 3 is what you'll hit. There's currently no in-app settings
dialog for this — the fix is to either put a `frankiec` wrapper script on
your `PATH`, or edit the `_find_frankiec()` function (duplicated across
`app/frankie_language.py`, `app/diagnostics_panel.py`,
`app/stitch_manager.py`, `app/repl_widget.py`, and `app/doc_viewer.py`) to
point at your Frankie installation.

## Building a Standalone Binary

```bash
source venv/bin/activate
python build.py
```

Uses PyInstaller to produce a self-contained app in `dist/StitchIDE/` that
doesn't require a Python install to run.

## Troubleshooting

**"No such file or directory" / process fails to start immediately** — see
[Configuring the Frankie Path](#configuring-the-frankie-path) above.

**Check mode does nothing** — the file must be saved first; check mode
doesn't run against unsaved/temp buffers.

**Stitch Manager's registry section is empty** — the local (installed)
stitch listing always works, but the "Available in Registry" section
requires network access and fails silently (offline is a supported, if
less informative, state).

**REPL shows stray prompt characters** — if you see raw `fk>` fragments in
the REPL output, that's the real prompt leaking through; it should be
filtered out automatically. If you're seeing this, it likely means
`repl.py`'s prompt strings have changed since this guide was written.

## Known Limitations

- No bracket/keyword matching yet (e.g. clicking `do` doesn't highlight its
  matching `end`).
- No coverage gutter — `frankiec test --coverage` output isn't yet
  visualized in the editor gutter.
- The file browser doesn't currently filter or prioritize `.fk` files.
- No in-app settings dialog for configuring the Frankie install path (see
  above).
- No automated test suite for the IDE's own panel-parsing logic.

See `task.md` in this project for the up-to-date development checklist.
