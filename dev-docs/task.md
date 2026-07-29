# STITCH IDE — Task Tracker

> Updated 2026-07-29 (session 3). See `implementation_notes.md` for the
> coding-level detail behind each item.

## Session 3: Branding & Themes
- [x] README.md rewritten to be STITCH/Frankie-specific, with the new
      `stitch_banner.svg` embedded
- [x] USER_GUIDE.md created — full feature walkthrough
- [x] `stitch_icon.svg` wired in as the app/window icon (`main.py`)
- [x] Expanded the theme system from 6 to 16 themes (`app/themes.py`):
      added Dracula, Nord, One Dark, Monokai, Gruvbox Dark, Tokyo Night
      (dark) and GitHub Light, One Light, Gruvbox Light, Nord Light
      (light). Added `ThemeManager.theme_display_name()`/`is_dark()` and
      fixed the Theme menu to use real display names instead of
      title-casing the dict key (was about to mislabel "GitHub Light" as
      "Github Light"); menu now separates dark/light groups visually.
      Verified: all 16 themes' colors parse as valid `QColor`s, and cycling
      `MainWindow` through every theme applies cleanly with no errors.

## Phase 1: Project Scaffolding
- [x] Copy BASE files to STITCH directory
- [x] Update main.py (app name → "Stitch IDE", org → "StitchIDE")
- [x] Update build.py (`APP_NAME` → `"StitchIDE"`)

## Phase 2: Core Language Provider
- [x] Create `frankie_language.py` (syntax highlighting + execution)
- [x] Wire provider into `main_window.py`
- [x] Verified end-to-end against the real `frankiec.py`: Run, Test, Check,
      Format, Build, and Bundle modes all produce correct output when driven
      through the actual GUI code paths (headless QProcess run, not just
      manual CLI checks)

## Phase 3: Editor Enhancements
- [x] Comment toggling (Ctrl+/) — in `main_window.py::_toggle_comment`
- [x] Auto-indent after block-opening keywords/`do` — `editor.py`'s
      `keyPressEvent` + new `LanguageProvider` hooks
      (`indent_after_keywords()`, `indent_after_suffix_pattern()`)
- [x] Auto-dedent on block-closing/continuation keywords (`end`, `else`,
      `elsif`, `when`, `rescue`, `ensure`) — triggers on Enter, matched
      against the *first word token* of the finished line (handles `rescue e`,
      `when 90..100`, etc., and avoids false positives on identifiers like
      `elsewhere_var`)
- [x] Verified against real indentation patterns from `fizzbuzz.fk`,
      `calculator.fk`-style `if/elsif/else`, nested `def`/`if`/`while`,
      `begin/rescue/ensure`, `case/when`, and trailing `do |x|` blocks
- [ ] Bracket/keyword matching (highlight matching `do`/`end`, `def`/`end`)
      — **not started**, lower priority than the above

## Phase 4: Frankie Menu & Shortcuts
- [x] Frankie menu (Run, Test, Check, Format, Build, Bundle, Open REPL)
- [x] Keyboard shortcuts (Ctrl+R, Ctrl+T, Ctrl+Shift+C, Ctrl+Shift+F, Ctrl+Shift+B)
- [x] Mode selector toolbar combo box
- [ ] `F5` "Run with debugger" — not implemented, no debugger integration exists

## Phase 5: REPL Widget
- [x] `repl_widget.py` — persistent `frankiec repl --no-banner` QProcess,
      history navigation, wired into bottom-tab panel
- [x] **Fixed a real bug this session**: the widget assumed the REPL's prompt
      was `"frankie> "` / `"frankie» "`; the actual prompt strings (from
      `repl.py:332-333`) are `"fk> "` and the continuation prompt `"... "`.
      Before the fix, prompt lines leaked into the output pane instead of
      being filtered. Verified fixed by driving a real REPL session
      headlessly (`1 + 1` → `=> 2`, multi-statement session with `mean(x)`)

## Phase 6: Diagnostics Panel
- [x] `diagnostics_panel.py` — runs `frankiec check`, parses real output
      format, clickable list jumps to line via `goto_line` signal
- [x] Auto-check on save wired in `main_window.py::_auto_check_on_save`
- [x] Removed dead `_SUMMARY_RE` (was defined, never used)
- [x] Verified against both a clean file and a file with a real static-analysis
      error (undefined function) — correct icon, line number, and click-data

## Phase 7: Stitch Manager
- [x] `stitch_manager.py` — list/verify/update/install, parses real
      `frankiec stitch list/verify` output
- [x] Verified `refresh_list()` against the live registry — correctly
      sections "none installed" vs. "Available in Registry" with `⬇` markers

## Phase 8: Doc Viewer & Coverage
- [x] `doc_viewer.py` — embedded quick-reference + `frankiec docs <file>` mode
- [x] Fixed `SyntaxWarning` in `doc_viewer.py` — the `QUICK_REFERENCE` string
      used `\#{name}` (invalid escape) instead of `#{name}`; this was an
      actual display bug (a stray backslash would have shown up in the
      rendered reference), not just a warning
- [ ] Create `coverage_gutter.py` (reads `.frankie_coverage.json`, green/red
      gutter marks, per-file % in status bar) — **not started**, lowest
      priority remaining item

## Newly Discovered Gaps
- [ ] `file_browser.py` has no `.fk`-first filtering/highlighting — still
      identical to BASE
- [x] `examples/` now has `hello.fk`, `fizzbuzz.fk`, `fibonacci.fk`,
      `calculator.fk`, `test_v119.fk` copied in from the Frankie repo
- [ ] No automated test suite exists for `app/` modules — the manual
      headless-QProcess verification this session (see
      `implementation_notes.md`) is not a substitute for real unit tests

## Suggested Next Session Order
1. `coverage_gutter.py` (last remaining net-new panel)
2. `.fk` filtering in `file_browser.py`
3. Bracket/keyword matching in the editor
4. A small unit-test suite for the panel output-parsing functions (feed
   canned `frankiec` output strings directly into `_parse_list_output`,
   `_on_check_finished`, etc. — no QProcess needed)
