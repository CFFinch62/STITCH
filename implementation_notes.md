# STITCH IDE — Implementation Notes (updated 2026-07-29, session 2)

This picks up from the session-1 review. Session 1 audited what existed and
wrote the original version of this doc; session 2 did the "suggested next
session order" work: quick fixes, editor auto-indent/dedent, sample files,
and a full manual run-through of every execution mode against the real
Frankie toolchain. See `task.md` for the checklist view.

## Current state in one paragraph

All of Phases 1, 2, 4, 5, 6, 7 are functionally complete and now **verified
end-to-end**, not just constructed-without-crashing: Run/Test/Check/Format/
Build/Bundle, the diagnostics panel, the REPL, and the stitch manager were
each driven headlessly through the real GUI code paths (`QT_QPA_PLATFORM=
offscreen`, real `QProcess` calls into the real `frankiec.py`) and produced
correct output. One real bug was found and fixed in the process (REPL prompt
filter). Phase 3's auto-indent/dedent is now done and verified against real
indentation patterns. Remaining: `coverage_gutter.py` (not started), `.fk`
filtering in the file browser (not started), bracket matching (not started).

## What changed this session

### Quick fixes (build.py, doc_viewer.py, diagnostics_panel.py)
- `build.py`: `APP_NAME` was still `"BaseIDE"` — now `"StitchIDE"`.
- `doc_viewer.py`: the `QUICK_REFERENCE` string used `\#{name}` inside a
  non-raw triple-quoted string. This wasn't just a `SyntaxWarning` — Python
  keeps unrecognized backslash escapes literally, so the rendered doc panel
  would have shown a stray backslash before every `#{...}` interpolation
  example. Fixed by removing the unnecessary backslash.
- `diagnostics_panel.py`: removed `_SUMMARY_RE`, a regex that was defined
  but never referenced anywhere.

### Editor auto-indent/dedent (`app/editor.py`, `app/language.py`, `app/frankie_language.py`)

This is the biggest piece of new code this session. Design:

- **`LanguageProvider` gained three new optional hook methods**
  (`app/language.py`), all with harmless no-op defaults so BASE's
  `PlainTextLanguageProvider` and any future language fork are unaffected:
  - `indent_unit() -> str` (default `"  "`, two spaces)
  - `indent_after_keywords() -> List[str]` — first-word keywords that mean
    the *next* line should indent one level deeper
  - `indent_after_suffix_pattern() -> Optional[re.Pattern]` — for trailing
    block-openers that aren't the first word (Frankie's `.each do |x|`)
  - `dedent_keywords() -> List[str]` — keywords that dedent *their own* line
    by one level when the line is finished

- **`FrankieLanguageProvider`** (`frankie_language.py`) supplies the actual
  Frankie lists:
  - `FRANKIE_INDENT_AFTER_KEYWORDS`: `def if elsif else unless while until
    for case when begin rescue ensure record enum test benchmark loop`
  - `FRANKIE_INDENT_AFTER_SUFFIX`: `re.compile(r"\bdo(\s*\|[^|]*\|)?\s*$")`
    — matches trailing `do` with optional `|block params|`
  - `FRANKIE_DEDENT_KEYWORDS`: `end else elsif when rescue ensure`

- **`CodeEditor.keyPressEvent`** (`editor.py`) intercepts Enter/Return only;
  every other key falls through to the normal `QPlainTextEdit` behavior.
  On Enter:
  1. Check the line being left: if its **first word token** is in
     `dedent_keywords()`, dedent that line by one `indent_unit()` first.
     Matching on the first word token (not the whole line) is what makes
     `rescue e`, `when 90..100`, and `elsif x == 10` dedent correctly —
     they all carry content after the keyword.
  2. Insert the newline.
  3. Compute the new line's indent from the (possibly just-dedented)
     previous line: base indent, +1 level if that line's first word is in
     `indent_after_keywords()` or its stripped text matches
     `indent_after_suffix_pattern()`.

  **Important design decision**: the dedent check fires **on Enter**, not
  per-keystroke. An earlier version checked on every keystroke (matching
  when the trimmed line-so-far exactly equaled a keyword) and had a real bug:
  typing an identifier like `elsewhere_var` or `ensure_cleanup_flag`
  triggered a false dedent the instant the prefix `else`/`ensure` was
  complete, before the rest of the identifier was typed. Moving the check to
  Enter-time and matching on the tokenized first word (regex identifier
  matching naturally treats `elsewhere_var` as one token, never a truncated
  `else`) fixes this with no per-keystroke risk. This was verified with a
  headless `QTest.keyClicks` test — see below.

  One known limitation: because the dedent check only runs on Enter, the
  very last line of a buffer (if the user never presses Enter after it)
  won't get dedented. Minor edge case, not fixed this session.

- Verification performed via headless `QTest.keyClicks`-driven typing
  (not just static code review) reproducing real patterns from the Frankie
  examples: `fizzbuzz.fk`'s `for/if/elsif/else/end/end`, nested
  `def/if/while/end/end/end`, trailing `.map do |x| ... end`,
  `begin/rescue/ensure/end`, and `case/when/when/else/end`. All produced
  output byte-identical to the real hand-written example files' indentation.

### Sample files (`examples/`)

Copied `hello.fk`, `fizzbuzz.fk`, `fibonacci.fk`, `calculator.fk`, and
`test_v119.fk` from the Frankie repo's own `examples/` directory. These give
the IDE something to open on first launch and were used as the basis for
this session's manual verification pass.

### REPL prompt bug (`app/repl_widget.py`)

Found by actually running the REPL headlessly rather than just reading the
code: `_on_stdout` was filtering `"frankie> "` / `"frankie» "` out of REPL
output to hide the prompt, and `_send_input` was echoing the same
`"frankie> "` prefix when displaying what the user typed. Neither string
matches the real REPL. `repl.py:332-333` defines the actual prompts as
`prompt_main = "fk> "` and `prompt_cont = "... "`. Before the fix, raw `fk> `
prompt fragments were leaking into the REPL output pane. Fixed both the
filter and the echo prefix to match the real strings, then re-verified with
a multi-statement headless REPL session (`1 + 1` → `=> 2`, then
`x = [1,2,3]`, then `mean(x)` → `=> 2.0`) — output is now clean.

## Verification performed this session (all headless, `QT_QPA_PLATFORM=offscreen`)

Every check below drove the **actual application code** (`MainWindow`,
`FrankieLanguageProvider`, `DiagnosticsPanel`, `ReplWidget`,
`StitchManagerPanel`) via real `QProcess` calls into the real
`~/.../LANGUAGES/Frankie/frankiec.py` — not mocks, and not just reading the
source and reasoning about it:

1. `MainWindow()` constructs without error.
2. Run mode on `examples/hello.fk` (opened as a real saved file, not a temp
   file) → correct stdout captured in the terminal pane, exit code 0.
3. Check mode on a clean file → diagnostics panel shows "✅ No issues".
4. Check mode on a deliberately broken file (`greeet` instead of `greet`,
   an undefined-function error) → diagnostics panel shows the correct 🔴
   icon, line number, and message, and the click-data `(file_path, line)`
   tuple used for jump-to-line is correct. (Scratch file was deleted after
   the test — not committed.)
5. Test mode on `examples/test_v119.fk` (12 real assertions across type
   annotations, breakpoints, UDP sockets, enums, benchmarks) → all 12 pass,
   output renders correctly in the terminal.
6. Format, Build, and Bundle modes on `examples/hello.fk` — all three ran
   correctly against the real saved file path (not just the temp-file
   fallback path). This left `hello.py` and `hello_bundle.py` artifacts in
   `examples/`, which were deleted afterward since they're run-time
   byproducts, not part of the sample set.
7. REPL: started the real `frankiec repl --no-banner` process, sent
   multiple expressions, verified correct `=>` results and clean output
   (see prompt bug above).
8. Stitch manager: `refresh_list()` against the live registry — correctly
   shows "(none installed)" and sections off "Available in Registry" with
   `⬇` markers for each package name.

## Path resolution for `frankiec` (unchanged from session 1)

Every panel/provider file (`frankie_language.py`, `diagnostics_panel.py`,
`stitch_manager.py`, `repl_widget.py`, `doc_viewer.py`) independently defines
the same `_find_frankiec()`: `PATH` → hardcoded known repo path → bare
`"frankiec"` fallback. Still duplicated 5x; still works; still a candidate
for extraction into a shared helper if a Settings dialog is ever added (see
the still-open "Open Question" in `implementation_plan.md`).

## Remaining known rough edges (unchanged from session 1 unless noted)

- `frankie_language.py::_get_current_file_path` and
  `doc_viewer.py::_get_current_file` duplicate the same parent-walking logic.
- `main_window.py`'s five `_run_*` methods (`_run_test`, `_run_check`,
  `_run_format`, `_run_build`, `_run_bundle`) follow an identical
  stash-mode/force-mode/restore-mode pattern. Not wrong, just repetitive.
- No unit tests exist yet for any `app/` module's parsing logic. This
  session's verification was manual/headless, which caught two real bugs
  (REPL prompt, doc_viewer escape) that static reading missed — a good sign
  that a real test suite feeding canned `frankiec` output into
  `_parse_list_output`, `_on_check_finished`, etc. directly (no QProcess
  needed) would keep paying off.
- `stitch_manager.py::_show_output` only shows the last 4 lines of raw
  verify/update output — a simplification flagged in session 1, still true.
