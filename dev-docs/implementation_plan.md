# Frankie Language Review & STITCH IDE Implementation Plan

## Part 1: Frankie Language Review

### Architecture Overview

Frankie is a **transpiler** (source-to-source compiler) that compiles `.fk` files into Python source code, then executes the result via Python's `exec()`. The pipeline is:

```mermaid
graph LR
    A[".fk source"] --> B["Lexer<br/>(lexer.py)"]
    B --> C["Parser<br/>(parser.py)"]
    C --> D["CodeGen<br/>(codegen.py)"]
    D --> E["Python source<br/>(string)"]
    E --> F["exec()"]
    F --> G["Runtime<br/>(frankie_stdlib.py)"]
```

The entire compiler + runtime is **pure Python** — zero external dependencies, ~270KB of code total across 6 core files.

---

### ✅ Pros / Strengths

| Category | Strength | Details |
|---|---|---|
| **Design Philosophy** | Clean multi-language fusion | Borrows the best syntax from Ruby (do/end, unless, interpolation), R (pipe `\|>`, stats), Python (semantics), Fortran (do-while, `//`, `**`) |
| **Developer Experience** | Batteries-included tooling | CLI ships with: formatter (`fmt`), linter (`check`), docs generator, REPL, scaffolder, bundler, watcher, LSP server, debugger |
| **Zero Dependencies** | Pure Python stdlib only | No pip install needed — everything from HTTP server to SQLite to SMTP works out of the box |
| **Testing** | Built-in test framework | `assert_eq`, `assert_true`, `assert_match`, `assert_nil`, `assert_raises`, `assert_approx_eq`, test groups with tags/filters, coverage |
| **Package System** | Stitches with lockfile | `stitch.lock` with SHA-256 pinning, `verify`/`update` commands, install from URLs |
| **Web Server** | Sinatra-style routing | `web_app()`, WebSockets, middleware, static files, sessions, cookies — all zero-dep |
| **Error Messages** | Beautiful error formatting | Boxed compile/runtime errors with source context, automatic Python→Frankie line mapping |
| **Static Analysis** | `frankiec check` | Catches undefined vars/functions, wrong argument counts, unused locals, gradual type annotations (v1.19) |
| **LSP** | Full language server | Diagnostics, completion, hover docs — works in VS Code, Neovim, Helix, Zed |
| **Multi-file** | `require`, `import`, `stitch` | Namespaced imports (v1.17), automatic `.fk` resolution, cross-file traceback accuracy |
| **Bundler** | `frankiec bundle` | Produces a self-contained `.py` — stdlib inlined, all dependencies resolved, runs anywhere with Python |
| **Procedural Design** | No class overhead | Proudly procedural — functions, records, data. Simpler mental model for learners |
| **Rich Stdlib** | 3,800+ lines of builtins | Math, stats, regex, file I/O, JSON, CSV, HTTP, SQLite, dates, path helpers, shell execution |

---

### ⚠️ Cons / Concerns

#### 1. `exec()` — The Elephant in the Room

> [!CAUTION]
> **Frankie's entire execution model is built on Python's `exec()`.**

```python
# frankiec.py line 130
exec(compile(py_source, fk_file, 'exec'), exec_globals)
```

| Risk | Impact | Severity |
|---|---|---|
| **Security** | `exec()` executes arbitrary code in the host Python process. A malicious `.fk` file has full access to the filesystem, network, and OS. | 🔴 High |
| **Sandboxing** | There is **no sandboxing** — Frankie code can `import os`, call `os.system()`, etc. via the stdlib's `shell()` function or by injecting Python through interpolation tricks | 🔴 High |
| **Debugging** | Stack traces must be reverse-mapped from generated Python lines to `.fk` source lines via `line_map` — this is fragile | 🟡 Medium |
| **Performance** | `exec()` is slower than direct interpretation or compiled execution — each run recompiles from source | 🟡 Medium |
| **IDE Integration** | Cannot easily attach a standard Python debugger to the generated code without the line-map translation layer | 🟡 Medium |

> [!NOTE]
> The `exec()` approach is a **reasonable pragmatic choice** for a hobby/educational language. It lets Frankie leverage Python's entire ecosystem without writing a bytecode VM. The security concern is real but no worse than running any Python script — the user is already trusting the code they execute. The `frankiec bundle` command even makes the exec boundary invisible by inlining everything into one `.py`.

#### 2. Namespace Pollution via `from frankie_stdlib import *`

```python
# codegen.py line 72 — every generated .fk file starts with:
from frankie_stdlib import *
```

This dumps **hundreds** of symbols into the global namespace. A Frankie program cannot safely use names like `match`, `format`, `exit`, `seq`, `rep` as variable names without colliding with stdlib functions.

#### 3. `require` Uses Caller Frame Manipulation

```python
# frankie_stdlib.py line 450-453
_frame = inspect.currentframe().f_back
if _frame:
    _frame.f_globals.update({...})
```

The `_fk_require()` and `_fk_stitch()` functions use `inspect.currentframe().f_back` to inject definitions into the **calling scope**. This is:
- Fragile (depends on call stack depth)
- Non-standard (CPython-specific frame manipulation)
- Invisible to static analysis tools

#### 4. No Bytecode / No VM

Unlike languages with a bytecode intermediate (Lua, Ruby, Erlang), Frankie generates Python source text that gets `exec()`d. This means:
- No incremental compilation
- No code caching between runs
- Startup cost on every `frankiec run`

#### 5. Identifier Escaping Is Lossy

```python
# codegen.py line 13-22
def _py_safe(name):
    name = name.replace('?', '_q').replace('!', '_bang')
    if name in _PY_KEYWORDS:
        name = name + '_'
    return name
```

`even?` → `even_q`, `save!` → `save_bang`. This works but means generated Python is less readable, and **two different Frankie names could theoretically collide** (e.g., a user-defined `even_q` vs the transformed `even?`).

#### 6. Limited Type System

While v1.19 added gradual type annotations, they are:
- Optional (annotations are ignored at runtime)
- Only checked by `frankiec check --strict`
- No generics (`Vector<Int>` not supported)
- No type inference across function boundaries

#### 7. Single-Threaded Model

`spawn` uses Python `threading.Thread`, but there's no async/await, no event loop, and Python's GIL limits true parallelism. `parallel_map` uses a thread pool, which is fine for I/O but not CPU-bound work.

#### 8. Error Recovery

The parser does not recover from errors — a single syntax mistake stops parsing entirely. This means the LSP can only show **one error at a time** until the first one is fixed.

---

### Overall Assessment

> [!IMPORTANT]
> Frankie is a **well-designed educational/hobby language** with impressive tooling for its size. The `exec()` concern is architectural but not a dealbreaker — it's the same model used by CoffeeScript (compiles to JS), and many DSLs. The language has **excellent IDE integration potential** thanks to its existing LSP, formatter, linter, and TextMate grammar.

---

## Part 2: Can Frankie Use the BASE IDE?

**Yes, absolutely.** The BASE IDE is explicitly designed for this exact use case.

The BASE framework provides:
- ✅ `LanguageProvider` ABC with `name`, `file_extensions`, `create_highlighter()`, `run()`, `handle_input()`, `create_toolbar_widget()`
- ✅ `RuleBasedHighlighter` for regex-based syntax highlighting
- ✅ `TerminalPane` for output/input
- ✅ Theme system with `SyntaxColors`
- ✅ File browser, tabbed editors, find/replace, status bar

Frankie provides:
- ✅ A clean compiler API: `compile_source()`, `run_file()`
- ✅ Keyword and builtin lists (from the LSP and TextMate grammar)
- ✅ An LSP server (could be integrated for live diagnostics)
- ✅ A formatter (`frankie_fmt.py`)
- ✅ A REPL (`repl.py`)
- ✅ A static analyzer (`compiler/analyzer.py`)

The BLADE IDE fork demonstrates the exact pattern: create a `FrankieLanguageProvider`, register keyword rules, and wire up execution via `QProcess`.

---

## Part 3: STITCH IDE — Implementation Plan

I propose naming the IDE **STITCH** (after Frankie's "stitched together" philosophy and its package system).

### Proposed Changes

---

### Core Language Provider

#### [NEW] [frankie_language.py](file:///home/chuck/Dropbox/Programming/Languages_and_Code/Programming_Projects/Programming_Tools/IDES/IDE_Suite%202/STITCH/app/frankie_language.py)

The heart of the IDE. A `FrankieLanguageProvider` that subclasses `LanguageProvider` with:

1. **Syntax Highlighting** — Full `RuleBasedHighlighter` with rules for:
   - Control keywords: `def`, `end`, `if`, `elsif`, `else`, `unless`, `while`, `until`, `for`, `in`, `do`, `begin`, `rescue`, `ensure`, `case`, `when`, `return`, `next`, `break`, `raise`, `require`, `stitch`, `import`, `error`, `test`, `enum`, `benchmark`, `breakpoint`, `spawn`, `timeout`, `loop`, `const`, `record`
   - Print keywords: `puts`, `print`, `p`, `pp`
   - Logical operators: `and`, `or`, `not`
   - Builtin functions: all ~80+ stdlib functions (math, stats, file I/O, regex, HTTP, JSON, CSV, etc.)
   - String literals (double-quoted with `#{}` interpolation)
   - Single-quoted strings
   - Heredocs (`<<~TAG`)
   - Numbers (integers, floats, scientific notation `2.5e-3`, underscored `1_250_000`)
   - Comments (`#`)
   - Symbols (`:name`)
   - Constants (`true`, `false`, `nil`)
   - Range operators (`..`, `...`)
   - Pipe operator (`|>`)
   - Lambda syntax (`-> (x) { ... }`)

2. **Execution** via `QProcess` calling `python3 frankiec.py run <file>`:
   - Writes source to a temp `.fk` file if unsaved
   - Uses saved file path if available
   - Pipes stdout/stderr to terminal
   - Supports interactive `input()` forwarding via `handle_input()`

3. **Toolbar Widgets**:
   - **Mode selector**: Run | Test | Check | Format | Build | Bundle
   - **Coverage toggle**: `--coverage` flag for test mode

---

### Additional IDE Features (Beyond BASE)

#### [NEW] [stitch_manager.py](file:///home/chuck/Dropbox/Programming/Languages_and_Code/Programming_Projects/Programming_Tools/IDES/IDE_Suite%202/STITCH/app/stitch_manager.py)

A **Stitch Manager Panel** (dockable) that:
- Lists installed stitches (project + global)
- Shows available stitches from the registry
- One-click install/update/verify
- Displays `stitch.lock` status (✓ verified / ⚠ modified / ✗ missing)
- Calls `frankiec stitch install|list|verify|update` via `QProcess`

#### [NEW] [diagnostics_panel.py](file:///home/chuck/Dropbox/Programming/Languages_and_Code/Programming_Projects/Programming_Tools/IDES/IDE_Suite%202/STITCH/app/diagnostics_panel.py)

A **Diagnostics Panel** below the terminal that:
- Runs `frankiec check` on save (configurable)
- Displays errors/warnings in a clickable list (jumps to line in editor)
- Color-coded: 🔴 errors, 🟡 warnings
- Integrates with the static analyzer output

#### [NEW] [repl_widget.py](file:///home/chuck/Dropbox/Programming/Languages_and_Code/Programming_Projects/Programming_Tools/IDES/IDE_Suite%202/STITCH/app/repl_widget.py)

An **Interactive REPL Tab** that:
- Spawns `frankiec repl --no-banner` as a persistent `QProcess`
- Sends input lines to stdin
- Displays output with syntax coloring
- Supports `_` (last result) and `help <function>`
- History navigation

#### [MODIFY] [main_window.py](file:///home/chuck/Dropbox/Programming/Languages_and_Code/Programming_Projects/Programming_Tools/IDES/IDE_Suite%202/STITCH/app/main_window.py)

Extend the main window with:
- Window title: "Stitch IDE"
- **Frankie menu**: Run | Test | Check | Format | Build | Bundle | REPL
- **Frankie-specific keyboard shortcuts**:
  - `Ctrl+R` — Run current file
  - `Ctrl+T` — Run tests
  - `Ctrl+Shift+C` — Check (lint)
  - `Ctrl+Shift+F` — Format
  - `Ctrl+Shift+B` — Build to Python
  - `F5` — Run with debugger
- **Status bar additions**: Frankie version, current mode indicator
- **View menu additions**: Toggle Stitch Manager, Toggle Diagnostics, Toggle REPL
- **Help menu**: Frankie language reference (opens docs in a tab)
- Default new tab uses `.fk` extension and Frankie boilerplate

#### [MODIFY] [editor.py](file:///home/chuck/Dropbox/Programming/Languages_and_Code/Programming_Projects/Programming_Tools/IDES/IDE_Suite%202/STITCH/app/editor.py)

- **Auto-indent**: After `def`, `if`, `unless`, `while`, `until`, `for`, `do`, `begin`, `case`, `when` — indent next line
- **Auto-dedent**: When typing `end`, `else`, `elsif`, `rescue`, `ensure`, `when` — dedent current line
- **Bracket matching**: Highlight matching `do`/`end`, `begin`/`end`, `def`/`end`
- **Comment toggling**: `Ctrl+/` to toggle `#` comments on selected lines
- **Snippet insertion**: Common patterns (def/end, if/end, begin/rescue/end, test do/end)

#### [NEW] [doc_viewer.py](file:///home/chuck/Dropbox/Programming/Languages_and_Code/Programming_Projects/Programming_Tools/IDES/IDE_Suite%202/STITCH/app/doc_viewer.py)

A **Documentation Viewer** tab/panel:
- Renders `frankiec docs <file>` output as formatted HTML
- Shows stdlib function signatures and documentation
- Keyword/builtin reference with examples
- Links to the language spec

#### [NEW] [coverage_gutter.py](file:///home/chuck/Dropbox/Programming/Languages_and_Code/Programming_Projects/Programming_Tools/IDES/IDE_Suite%202/STITCH/app/coverage_gutter.py)

**Coverage gutter markers** in the editor:
- After `frankiec test --coverage`, reads `.frankie_coverage.json`
- Marks covered lines green, uncovered lines red in the gutter
- Shows per-file coverage percentage in status bar

---

### Files Copied from BASE (Modified)

These files are forked from BASE with Frankie-specific customizations:

| File | Changes |
|---|---|
| `main.py` | App name → "Stitch IDE", org → "StitchIDE" |
| `app/main_window.py` | Frankie provider, Frankie menu, shortcuts, panels |
| `app/editor.py` | Auto-indent/dedent for Frankie, comment toggling |
| `app/syntax.py` | No changes needed (reused as-is) |
| `app/themes.py` | No changes needed (reused as-is) |
| `app/language.py` | No changes needed (reused as-is) |
| `app/terminal.py` | No changes needed (reused as-is) |
| `app/file_browser.py` | Filter to show `.fk` files prominently |
| `app/find_replace.py` | No changes needed (reused as-is) |
| `build.py` | APP_NAME → "Stitch IDE" |
| `run.sh` / `setup.sh` | No changes needed |
| `requirements.txt` | No changes needed (PyQt6 only) |

---

### Summary of New Files

| File | Purpose |
|---|---|
| `app/frankie_language.py` | Language provider: highlighting, execution, toolbar |
| `app/stitch_manager.py` | Stitch package manager panel |
| `app/diagnostics_panel.py` | Live linting results panel |
| `app/repl_widget.py` | Interactive REPL tab |
| `app/doc_viewer.py` | Documentation viewer |
| `app/coverage_gutter.py` | Code coverage gutter markers |

---

## Open Questions

> [!IMPORTANT]
> **Frankie installation path**: Where is `frankiec.py` installed on your system? The IDE needs to know the absolute path to invoke `python3 frankiec.py run`. Should we:
> - (a) Auto-detect from `PATH` (if `frankiec` wrapper is installed via `install.py`)
> - (b) Hard-code the path to your Frankie repo
> - (c) Add a Settings dialog to configure it

> [!IMPORTANT]
> **IDE naming**: I proposed "STITCH" — does this work for you, or do you prefer something else (e.g., BOLT, IGOR, LAB)?

> [!IMPORTANT]
> **Priority order**: Which features should we build first? I suggest:
> 1. Core provider (syntax + execution) — the minimum viable IDE
> 2. Auto-indent/dedent
> 3. REPL widget
> 4. Diagnostics panel (lint on save)
> 5. Stitch manager
> 6. Doc viewer
> 7. Coverage gutter

## Verification Plan

### Automated Tests
- Open a `.fk` file, verify syntax highlighting covers all token types
- Run `examples/hello.fk` from the IDE, verify output appears in terminal
- Run `examples/test_v119.fk` in test mode, verify pass/fail output
- Verify `frankiec check` results appear in diagnostics panel
- Verify REPL responds to typed expressions

### Manual Verification
- Visual inspection of syntax highlighting against VS Code with the Frankie TextMate grammar
- Theme switching — all Frankie-specific UI stays consistent
- Test interactive programs (input prompts forwarded correctly)
