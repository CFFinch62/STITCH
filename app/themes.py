from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from PyQt6.QtCore import QObject, QSettings, pyqtSignal
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication, QWidget


@dataclass
class SyntaxColors:
    keyword: str = "#569cd6"
    builtin: str = "#e5a645"
    string: str = "#98c379"
    number: str = "#d19a66"
    comment: str = "#5c6370"
    literal: str = "#56b6c2"
    operator: str = "#c678dd"
    identifier: str = "#abb2bf"


@dataclass
class UITheme:
    name: str
    is_dark: bool
    background: str
    foreground: str
    accent: str
    accent_hover: str
    panel_background: str
    panel_border: str
    browser_background: str
    browser_item_hover: str
    browser_item_selected: str
    editor_background: str
    editor_foreground: str
    editor_line_highlight: str
    editor_selection: str
    editor_gutter_bg: str
    editor_gutter_fg: str
    terminal_background: str
    terminal_foreground: str
    scrollbar_background: str
    scrollbar_handle: str
    scrollbar_handle_hover: str
    button_background: str
    button_foreground: str
    button_hover: str
    button_pressed: str
    input_background: str
    input_border: str
    input_focus_border: str
    success: str
    warning: str
    error: str
    info: str
    syntax: SyntaxColors = field(default_factory=SyntaxColors)
    scope_depth_colors: List[str] = field(default_factory=lambda: ["#f9c74f", "#577590", "#90be6d", "#9b5de5"])


DARK_THEME = UITheme(
    name="Dark",
    is_dark=True,
    background="#1e1e2e",
    foreground="#cdd6f4",
    accent="#89b4fa",
    accent_hover="#74c7ec",
    panel_background="#181825",
    panel_border="#313244",
    browser_background="#181825",
    browser_item_hover="#585b70",
    browser_item_selected="#89b4fa",
    editor_background="#1e1e2e",
    editor_foreground="#cdd6f4",
    editor_line_highlight="#2a2a3c",
    editor_selection="#44475a",
    editor_gutter_bg="#181825",
    editor_gutter_fg="#6c7086",
    terminal_background="#11111b",
    terminal_foreground="#cdd6f4",
    scrollbar_background="#181825",
    scrollbar_handle="#45475a",
    scrollbar_handle_hover="#585b70",
    button_background="#45475a",
    button_foreground="#cdd6f4",
    button_hover="#585b70",
    button_pressed="#313244",
    input_background="#313244",
    input_border="#45475a",
    input_focus_border="#89b4fa",
    success="#a6e3a1",
    warning="#f9e2af",
    error="#f38ba8",
    info="#89b4fa",
    syntax=SyntaxColors(
        keyword="#89b4fa",
        builtin="#f9e2af",
        string="#a6e3a1",
        number="#fab387",
        comment="#6c7086",
        literal="#94e2d5",
        operator="#cba6f7",
        identifier="#cdd6f4",
    ),
)

LIGHT_THEME = UITheme(
    name="Light",
    is_dark=False,
    background="#eff1f5",
    foreground="#4c4f69",
    accent="#1e66f5",
    accent_hover="#2a7afd",
    panel_background="#e6e9ef",
    panel_border="#bcc0cc",
    browser_background="#e6e9ef",
    browser_item_hover="#acb0be",
    browser_item_selected="#1e66f5",
    editor_background="#eff1f5",
    editor_foreground="#4c4f69",
    editor_line_highlight="#dce0e8",
    editor_selection="#acb0be",
    editor_gutter_bg="#e6e9ef",
    editor_gutter_fg="#8c8fa1",
    terminal_background="#dce0e8",
    terminal_foreground="#4c4f69",
    scrollbar_background="#e6e9ef",
    scrollbar_handle="#bcc0cc",
    scrollbar_handle_hover="#acb0be",
    button_background="#bcc0cc",
    button_foreground="#4c4f69",
    button_hover="#acb0be",
    button_pressed="#ccd0da",
    input_background="#ccd0da",
    input_border="#bcc0cc",
    input_focus_border="#1e66f5",
    success="#40a02b",
    warning="#df8e1d",
    error="#d20f39",
    info="#1e66f5",
    syntax=SyntaxColors(
        keyword="#1e66f5",
        builtin="#df8e1d",
        string="#40a02b",
        number="#fe640b",
        comment="#8c8fa1",
        literal="#179299",
        operator="#8839ef",
        identifier="#4c4f69",
    ),
)

GREY_THEME = UITheme(
    name="Grey",
    is_dark=True,
    background="#2b2d30",
    foreground="#bcbec4",
    accent="#4a9eff",
    accent_hover="#5eadff",
    panel_background="#25262a",
    panel_border="#3c3f41",
    browser_background="#25262a",
    browser_item_hover="#5a5d62",
    browser_item_selected="#4a9eff",
    editor_background="#2b2d30",
    editor_foreground="#bcbec4",
    editor_line_highlight="#323437",
    editor_selection="#214283",
    editor_gutter_bg="#25262a",
    editor_gutter_fg="#6c6f73",
    terminal_background="#1e1f22",
    terminal_foreground="#bcbec4",
    scrollbar_background="#25262a",
    scrollbar_handle="#4a5157",
    scrollbar_handle_hover="#5a5d62",
    button_background="#4a5157",
    button_foreground="#bcbec4",
    button_hover="#5a5d62",
    button_pressed="#3c3f41",
    input_background="#3c3f41",
    input_border="#4a5157",
    input_focus_border="#4a9eff",
    success="#6aab73",
    warning="#d5b778",
    error="#c75450",
    info="#4a9eff",
    syntax=SyntaxColors(
        keyword="#6897bb",
        builtin="#d5b778",
        string="#6a8759",
        number="#d19a66",
        comment="#6c6f73",
        literal="#6897bb",
        operator="#cc7832",
        identifier="#bcbec4",
    ),
)

SOLARIZED_LIGHT_THEME = UITheme(
    name="Solarized Light",
    is_dark=False,
    background="#fdf6e3",
    foreground="#657b83",
    accent="#268bd2",
    accent_hover="#2aa1f5",
    panel_background="#eee8d5",
    panel_border="#93a1a1",
    browser_background="#eee8d5",
    browser_item_hover="#839496",
    browser_item_selected="#268bd2",
    editor_background="#fdf6e3",
    editor_foreground="#657b83",
    editor_line_highlight="#eee8d5",
    editor_selection="#eee8d5",
    editor_gutter_bg="#eee8d5",
    editor_gutter_fg="#93a1a1",
    terminal_background="#eee8d5",
    terminal_foreground="#657b83",
    scrollbar_background="#eee8d5",
    scrollbar_handle="#93a1a1",
    scrollbar_handle_hover="#839496",
    button_background="#93a1a1",
    button_foreground="#fdf6e3",
    button_hover="#839496",
    button_pressed="#eee8d5",
    input_background="#eee8d5",
    input_border="#93a1a1",
    input_focus_border="#268bd2",
    success="#859900",
    warning="#b58900",
    error="#dc322f",
    info="#268bd2",
    syntax=SyntaxColors(
        keyword="#268bd2",
        builtin="#b58900",
        string="#859900",
        number="#cb4b16",
        comment="#93a1a1",
        literal="#2aa198",
        operator="#d33682",
        identifier="#657b83",
    ),
)

SOLARIZED_DARK_THEME = UITheme(
    name="Solarized Dark",
    is_dark=True,
    background="#002b36",
    foreground="#839496",
    accent="#268bd2",
    accent_hover="#2aa1f5",
    panel_background="#073642",
    panel_border="#586e75",
    browser_background="#073642",
    browser_item_hover="#657b83",
    browser_item_selected="#268bd2",
    editor_background="#002b36",
    editor_foreground="#839496",
    editor_line_highlight="#073642",
    editor_selection="#073642",
    editor_gutter_bg="#073642",
    editor_gutter_fg="#586e75",
    terminal_background="#073642",
    terminal_foreground="#839496",
    scrollbar_background="#073642",
    scrollbar_handle="#586e75",
    scrollbar_handle_hover="#657b83",
    button_background="#586e75",
    button_foreground="#fdf6e3",
    button_hover="#657b83",
    button_pressed="#073642",
    input_background="#073642",
    input_border="#586e75",
    input_focus_border="#268bd2",
    success="#859900",
    warning="#b58900",
    error="#dc322f",
    info="#268bd2",
    syntax=SyntaxColors(
        keyword="#268bd2",
        builtin="#b58900",
        string="#859900",
        number="#cb4b16",
        comment="#586e75",
        literal="#2aa198",
        operator="#d33682",
        identifier="#839496",
    ),
)

HIGH_CONTRAST_THEME = UITheme(
    name="High Contrast",
    is_dark=True,
    background="#000000",
    foreground="#ffffff",
    accent="#4fc3f7",
    accent_hover="#81d4fa",
    panel_background="#0a0a0a",
    panel_border="#444444",
    browser_background="#0a0a0a",
    browser_item_hover="#555555",
    browser_item_selected="#4fc3f7",
    editor_background="#000000",
    editor_foreground="#ffffff",
    editor_line_highlight="#1a1a1a",
    editor_selection="#264f78",
    editor_gutter_bg="#0a0a0a",
    editor_gutter_fg="#888888",
    terminal_background="#0a0a0a",
    terminal_foreground="#ffffff",
    scrollbar_background="#0a0a0a",
    scrollbar_handle="#555555",
    scrollbar_handle_hover="#777777",
    button_background="#333333",
    button_foreground="#ffffff",
    button_hover="#555555",
    button_pressed="#222222",
    input_background="#1a1a1a",
    input_border="#555555",
    input_focus_border="#4fc3f7",
    success="#00ff00",
    warning="#ffff00",
    error="#ff4444",
    info="#4fc3f7",
    syntax=SyntaxColors(
        keyword="#6dcfff",
        builtin="#ffd700",
        string="#00ff7f",
        number="#ff8c00",
        comment="#888888",
        literal="#00e5ff",
        operator="#ff69b4",
        identifier="#ffffff",
    ),
)

DRACULA_THEME = UITheme(
    name="Dracula",
    is_dark=True,
    background="#282a36",
    foreground="#f8f8f2",
    accent="#bd93f9",
    accent_hover="#caa9fa",
    panel_background="#21222c",
    panel_border="#44475a",
    browser_background="#21222c",
    browser_item_hover="#44475a",
    browser_item_selected="#bd93f9",
    editor_background="#282a36",
    editor_foreground="#f8f8f2",
    editor_line_highlight="#343746",
    editor_selection="#44475a",
    editor_gutter_bg="#21222c",
    editor_gutter_fg="#6272a4",
    terminal_background="#21222c",
    terminal_foreground="#f8f8f2",
    scrollbar_background="#21222c",
    scrollbar_handle="#44475a",
    scrollbar_handle_hover="#6272a4",
    button_background="#44475a",
    button_foreground="#f8f8f2",
    button_hover="#6272a4",
    button_pressed="#343746",
    input_background="#343746",
    input_border="#44475a",
    input_focus_border="#bd93f9",
    success="#50fa7b",
    warning="#f1fa8c",
    error="#ff5555",
    info="#8be9fd",
    syntax=SyntaxColors(
        keyword="#ff79c6",
        builtin="#50fa7b",
        string="#f1fa8c",
        number="#bd93f9",
        comment="#6272a4",
        literal="#8be9fd",
        operator="#ffb86c",
        identifier="#f8f8f2",
    ),
)

NORD_THEME = UITheme(
    name="Nord",
    is_dark=True,
    background="#2e3440",
    foreground="#d8dee9",
    accent="#88c0d0",
    accent_hover="#8fbcbb",
    panel_background="#272c36",
    panel_border="#4c566a",
    browser_background="#272c36",
    browser_item_hover="#434c5e",
    browser_item_selected="#88c0d0",
    editor_background="#2e3440",
    editor_foreground="#d8dee9",
    editor_line_highlight="#3b4252",
    editor_selection="#434c5e",
    editor_gutter_bg="#272c36",
    editor_gutter_fg="#4c566a",
    terminal_background="#272c36",
    terminal_foreground="#d8dee9",
    scrollbar_background="#272c36",
    scrollbar_handle="#434c5e",
    scrollbar_handle_hover="#4c566a",
    button_background="#434c5e",
    button_foreground="#d8dee9",
    button_hover="#4c566a",
    button_pressed="#3b4252",
    input_background="#3b4252",
    input_border="#4c566a",
    input_focus_border="#88c0d0",
    success="#a3be8c",
    warning="#ebcb8b",
    error="#bf616a",
    info="#88c0d0",
    syntax=SyntaxColors(
        keyword="#81a1c1",
        builtin="#8fbcbb",
        string="#a3be8c",
        number="#b48ead",
        comment="#4c566a",
        literal="#88c0d0",
        operator="#d08770",
        identifier="#d8dee9",
    ),
)

ONE_DARK_THEME = UITheme(
    name="One Dark",
    is_dark=True,
    background="#282c34",
    foreground="#abb2bf",
    accent="#61afef",
    accent_hover="#528bff",
    panel_background="#21252b",
    panel_border="#181a1f",
    browser_background="#21252b",
    browser_item_hover="#2c313a",
    browser_item_selected="#61afef",
    editor_background="#282c34",
    editor_foreground="#abb2bf",
    editor_line_highlight="#2c313c",
    editor_selection="#3e4451",
    editor_gutter_bg="#21252b",
    editor_gutter_fg="#495162",
    terminal_background="#21252b",
    terminal_foreground="#abb2bf",
    scrollbar_background="#21252b",
    scrollbar_handle="#3e4451",
    scrollbar_handle_hover="#4b5263",
    button_background="#3e4451",
    button_foreground="#abb2bf",
    button_hover="#4b5263",
    button_pressed="#2c313a",
    input_background="#2c313a",
    input_border="#3e4451",
    input_focus_border="#61afef",
    success="#98c379",
    warning="#e5c07b",
    error="#e06c75",
    info="#61afef",
    syntax=SyntaxColors(
        keyword="#c678dd",
        builtin="#e5c07b",
        string="#98c379",
        number="#d19a66",
        comment="#5c6370",
        literal="#56b6c2",
        operator="#e06c75",
        identifier="#abb2bf",
    ),
)

MONOKAI_THEME = UITheme(
    name="Monokai",
    is_dark=True,
    background="#272822",
    foreground="#f8f8f2",
    accent="#66d9ef",
    accent_hover="#7edcf2",
    panel_background="#1e1f1c",
    panel_border="#3e3d32",
    browser_background="#1e1f1c",
    browser_item_hover="#3e3d32",
    browser_item_selected="#66d9ef",
    editor_background="#272822",
    editor_foreground="#f8f8f2",
    editor_line_highlight="#3e3d32",
    editor_selection="#49483e",
    editor_gutter_bg="#1e1f1c",
    editor_gutter_fg="#75715e",
    terminal_background="#1e1f1c",
    terminal_foreground="#f8f8f2",
    scrollbar_background="#1e1f1c",
    scrollbar_handle="#49483e",
    scrollbar_handle_hover="#75715e",
    button_background="#49483e",
    button_foreground="#f8f8f2",
    button_hover="#75715e",
    button_pressed="#3e3d32",
    input_background="#3e3d32",
    input_border="#49483e",
    input_focus_border="#66d9ef",
    success="#a6e22e",
    warning="#e6db74",
    error="#f92672",
    info="#66d9ef",
    syntax=SyntaxColors(
        keyword="#f92672",
        builtin="#a6e22e",
        string="#e6db74",
        number="#ae81ff",
        comment="#75715e",
        literal="#66d9ef",
        operator="#f92672",
        identifier="#f8f8f2",
    ),
)

GRUVBOX_DARK_THEME = UITheme(
    name="Gruvbox Dark",
    is_dark=True,
    background="#282828",
    foreground="#ebdbb2",
    accent="#fe8019",
    accent_hover="#fabd2f",
    panel_background="#1d2021",
    panel_border="#504945",
    browser_background="#1d2021",
    browser_item_hover="#3c3836",
    browser_item_selected="#fe8019",
    editor_background="#282828",
    editor_foreground="#ebdbb2",
    editor_line_highlight="#3c3836",
    editor_selection="#504945",
    editor_gutter_bg="#1d2021",
    editor_gutter_fg="#7c6f64",
    terminal_background="#1d2021",
    terminal_foreground="#ebdbb2",
    scrollbar_background="#1d2021",
    scrollbar_handle="#504945",
    scrollbar_handle_hover="#665c54",
    button_background="#504945",
    button_foreground="#ebdbb2",
    button_hover="#665c54",
    button_pressed="#3c3836",
    input_background="#3c3836",
    input_border="#504945",
    input_focus_border="#fe8019",
    success="#b8bb26",
    warning="#fabd2f",
    error="#fb4934",
    info="#83a598",
    syntax=SyntaxColors(
        keyword="#fb4934",
        builtin="#fabd2f",
        string="#b8bb26",
        number="#d3869b",
        comment="#928374",
        literal="#8ec07c",
        operator="#fe8019",
        identifier="#ebdbb2",
    ),
)

TOKYO_NIGHT_THEME = UITheme(
    name="Tokyo Night",
    is_dark=True,
    background="#1a1b26",
    foreground="#c0caf5",
    accent="#7aa2f7",
    accent_hover="#89b4fa",
    panel_background="#16161e",
    panel_border="#414868",
    browser_background="#16161e",
    browser_item_hover="#292e42",
    browser_item_selected="#7aa2f7",
    editor_background="#1a1b26",
    editor_foreground="#c0caf5",
    editor_line_highlight="#292e42",
    editor_selection="#33467c",
    editor_gutter_bg="#16161e",
    editor_gutter_fg="#414868",
    terminal_background="#16161e",
    terminal_foreground="#c0caf5",
    scrollbar_background="#16161e",
    scrollbar_handle="#414868",
    scrollbar_handle_hover="#565f89",
    button_background="#292e42",
    button_foreground="#c0caf5",
    button_hover="#414868",
    button_pressed="#1f2335",
    input_background="#1f2335",
    input_border="#414868",
    input_focus_border="#7aa2f7",
    success="#9ece6a",
    warning="#e0af68",
    error="#f7768e",
    info="#7dcfff",
    syntax=SyntaxColors(
        keyword="#bb9af7",
        builtin="#e0af68",
        string="#9ece6a",
        number="#ff9e64",
        comment="#565f89",
        literal="#7dcfff",
        operator="#f7768e",
        identifier="#c0caf5",
    ),
)

GITHUB_LIGHT_THEME = UITheme(
    name="GitHub Light",
    is_dark=False,
    background="#ffffff",
    foreground="#24292e",
    accent="#0366d6",
    accent_hover="#005cc5",
    panel_background="#f6f8fa",
    panel_border="#e1e4e8",
    browser_background="#f6f8fa",
    browser_item_hover="#e1e4e8",
    browser_item_selected="#0366d6",
    editor_background="#ffffff",
    editor_foreground="#24292e",
    editor_line_highlight="#f6f8fa",
    editor_selection="#c8e1ff",
    editor_gutter_bg="#f6f8fa",
    editor_gutter_fg="#959da5",
    terminal_background="#f6f8fa",
    terminal_foreground="#24292e",
    scrollbar_background="#f6f8fa",
    scrollbar_handle="#d1d5da",
    scrollbar_handle_hover="#c6cbd1",
    button_background="#eff3f6",
    button_foreground="#24292e",
    button_hover="#e1e4e8",
    button_pressed="#d1d5da",
    input_background="#ffffff",
    input_border="#e1e4e8",
    input_focus_border="#0366d6",
    success="#22863a",
    warning="#e36209",
    error="#d73a49",
    info="#0366d6",
    syntax=SyntaxColors(
        keyword="#d73a49",
        builtin="#6f42c1",
        string="#032f62",
        number="#005cc5",
        comment="#6a737d",
        literal="#005cc5",
        operator="#d73a49",
        identifier="#24292e",
    ),
)

ONE_LIGHT_THEME = UITheme(
    name="One Light",
    is_dark=False,
    background="#fafafa",
    foreground="#383a42",
    accent="#4078f2",
    accent_hover="#526fff",
    panel_background="#eaeaeb",
    panel_border="#d0d0d0",
    browser_background="#eaeaeb",
    browser_item_hover="#d0d0d0",
    browser_item_selected="#4078f2",
    editor_background="#fafafa",
    editor_foreground="#383a42",
    editor_line_highlight="#f0f0f1",
    editor_selection="#e5e5e6",
    editor_gutter_bg="#eaeaeb",
    editor_gutter_fg="#9d9d9f",
    terminal_background="#eaeaeb",
    terminal_foreground="#383a42",
    scrollbar_background="#eaeaeb",
    scrollbar_handle="#d0d0d0",
    scrollbar_handle_hover="#c0c0c1",
    button_background="#e5e5e6",
    button_foreground="#383a42",
    button_hover="#d0d0d0",
    button_pressed="#c0c0c1",
    input_background="#ffffff",
    input_border="#d0d0d0",
    input_focus_border="#4078f2",
    success="#50a14f",
    warning="#c18401",
    error="#e45649",
    info="#0184bc",
    syntax=SyntaxColors(
        keyword="#a626a4",
        builtin="#c18401",
        string="#50a14f",
        number="#986801",
        comment="#a0a1a7",
        literal="#0184bc",
        operator="#4078f2",
        identifier="#383a42",
    ),
)

GRUVBOX_LIGHT_THEME = UITheme(
    name="Gruvbox Light",
    is_dark=False,
    background="#fbf1c7",
    foreground="#3c3836",
    accent="#af3a03",
    accent_hover="#d65d0e",
    panel_background="#f2e5bc",
    panel_border="#d5c4a1",
    browser_background="#f2e5bc",
    browser_item_hover="#ebdbb2",
    browser_item_selected="#af3a03",
    editor_background="#fbf1c7",
    editor_foreground="#3c3836",
    editor_line_highlight="#ebdbb2",
    editor_selection="#d5c4a1",
    editor_gutter_bg="#f2e5bc",
    editor_gutter_fg="#a89984",
    terminal_background="#f2e5bc",
    terminal_foreground="#3c3836",
    scrollbar_background="#f2e5bc",
    scrollbar_handle="#d5c4a1",
    scrollbar_handle_hover="#bdae93",
    button_background="#ebdbb2",
    button_foreground="#3c3836",
    button_hover="#d5c4a1",
    button_pressed="#bdae93",
    input_background="#f2e5bc",
    input_border="#d5c4a1",
    input_focus_border="#af3a03",
    success="#79740e",
    warning="#b57614",
    error="#9d0006",
    info="#076678",
    syntax=SyntaxColors(
        keyword="#9d0006",
        builtin="#b57614",
        string="#79740e",
        number="#8f3f71",
        comment="#a89984",
        literal="#427b58",
        operator="#af3a03",
        identifier="#3c3836",
    ),
)

NORD_LIGHT_THEME = UITheme(
    name="Nord Light",
    is_dark=False,
    background="#eceff4",
    foreground="#2e3440",
    accent="#5e81ac",
    accent_hover="#81a1c1",
    panel_background="#e5e9f0",
    panel_border="#d8dee9",
    browser_background="#e5e9f0",
    browser_item_hover="#d8dee9",
    browser_item_selected="#5e81ac",
    editor_background="#eceff4",
    editor_foreground="#2e3440",
    editor_line_highlight="#e5e9f0",
    editor_selection="#d8dee9",
    editor_gutter_bg="#e5e9f0",
    editor_gutter_fg="#4c566a",
    terminal_background="#e5e9f0",
    terminal_foreground="#2e3440",
    scrollbar_background="#e5e9f0",
    scrollbar_handle="#d8dee9",
    scrollbar_handle_hover="#c8cedb",
    button_background="#d8dee9",
    button_foreground="#2e3440",
    button_hover="#c8cedb",
    button_pressed="#b8c0d1",
    input_background="#ffffff",
    input_border="#d8dee9",
    input_focus_border="#5e81ac",
    success="#4c7a3f",
    warning="#b8860b",
    error="#a13a44",
    info="#5e81ac",
    syntax=SyntaxColors(
        keyword="#5e81ac",
        builtin="#b8860b",
        string="#4c7a3f",
        number="#8f5a7c",
        comment="#7b88a1",
        literal="#3f7c7a",
        operator="#a13a44",
        identifier="#2e3440",
    ),
)

THEMES: Dict[str, UITheme] = {
    # Dark themes
    "dark": DARK_THEME,
    "grey": GREY_THEME,
    "solarized_dark": SOLARIZED_DARK_THEME,
    "high_contrast": HIGH_CONTRAST_THEME,
    "dracula": DRACULA_THEME,
    "nord": NORD_THEME,
    "one_dark": ONE_DARK_THEME,
    "monokai": MONOKAI_THEME,
    "gruvbox_dark": GRUVBOX_DARK_THEME,
    "tokyo_night": TOKYO_NIGHT_THEME,
    # Light themes
    "light": LIGHT_THEME,
    "solarized_light": SOLARIZED_LIGHT_THEME,
    "github_light": GITHUB_LIGHT_THEME,
    "one_light": ONE_LIGHT_THEME,
    "gruvbox_light": GRUVBOX_LIGHT_THEME,
    "nord_light": NORD_LIGHT_THEME,
}


class ThemeManager(QObject):
    theme_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._settings = QSettings("StitchIDE", "Stitch IDE")
        self._current_theme_name = self._load_saved_theme()
        self._current_theme = THEMES.get(self._current_theme_name, DARK_THEME)

    def available_themes(self) -> List[str]:
        return list(THEMES.keys())

    def theme_display_name(self, key: str) -> str:
        """Human-readable name for a theme key, e.g. 'github_light' -> 'GitHub Light'.

        Uses the theme's own `name` field rather than title-casing the key,
        since title-casing breaks on brand names like "GitHub".
        """
        theme = THEMES.get(key)
        return theme.name if theme is not None else key.replace("_", " ").title()

    def is_dark(self, key: str) -> bool:
        theme = THEMES.get(key)
        return theme.is_dark if theme is not None else True

    def current_theme(self) -> UITheme:
        return self._current_theme

    def current_theme_name(self) -> str:
        return self._current_theme_name

    def set_theme(self, name: str) -> None:
        if name not in THEMES:
            return
        self._current_theme_name = name
        self._current_theme = THEMES[name]
        self._settings.setValue("theme", name)
        self.theme_changed.emit(name)

    def apply_to_widget(self, widget: QWidget | None) -> None:
        if widget is None:
            return
        theme = self.current_theme()
        self._apply_theme_to_widget(widget, theme)
        for child in widget.findChildren(QWidget):
            self._apply_theme_to_widget(child, theme)

    def _apply_theme_to_widget(self, widget: QWidget, theme: UITheme) -> None:
        palette = widget.palette()
        palette.setColor(QPalette.ColorRole.Window, QColor(theme.background))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(theme.foreground))
        palette.setColor(QPalette.ColorRole.Base, QColor(theme.editor_background))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(theme.panel_background))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(theme.panel_background))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor(theme.foreground))
        palette.setColor(QPalette.ColorRole.Text, QColor(theme.foreground))
        palette.setColor(QPalette.ColorRole.Button, QColor(theme.button_background))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(theme.button_foreground))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(theme.browser_item_selected))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(theme.background))
        widget.setPalette(palette)
        widget.setAutoFillBackground(True)

        if hasattr(widget, "apply_theme"):
            widget.apply_theme(theme)
            return

        widget.setStyleSheet(self._build_stylesheet(theme))

    def _build_stylesheet(self, theme: UITheme) -> str:
        return f"""
        QWidget {{ background-color: {theme.background}; color: {theme.foreground}; }}
        QMainWindow, QDockWidget {{ background-color: {theme.background}; color: {theme.foreground}; }}
        QSplitter::handle {{ background-color: {theme.panel_border}; }}
        QTabWidget::pane {{ border: 1px solid {theme.panel_border}; background-color: {theme.background}; }}
        QTabBar::tab {{ background-color: {theme.panel_background}; color: {theme.foreground}; border: 1px solid {theme.panel_border}; padding: 6px 8px; }}
        QTabBar::tab:selected {{ background-color: {theme.editor_background}; color: {theme.accent}; }}
        QToolBar {{ background-color: {theme.panel_background}; border: 1px solid {theme.panel_border}; spacing: 4px; }}
        QToolButton, QPushButton {{ background-color: {theme.button_background}; color: {theme.button_foreground}; border: 1px solid {theme.input_border}; padding: 4px 8px; }}
        QToolButton:hover, QPushButton:hover {{ background-color: {theme.button_hover}; }}
        QToolButton:pressed, QPushButton:pressed {{ background-color: {theme.button_pressed}; }}
        QLineEdit, QPlainTextEdit, QTextEdit, QListWidget, QTreeView, QStatusBar, QMenu, QComboBox {{ background-color: {theme.panel_background}; color: {theme.foreground}; border: 1px solid {theme.input_border}; }}
        QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus {{ border: 1px solid {theme.input_focus_border}; }}
        QTreeView::item:hover, QListWidget::item:hover {{ background-color: {theme.browser_item_hover}; }}
        QTreeView::item:selected, QListWidget::item:selected {{ background-color: {theme.browser_item_selected}; color: {theme.background}; }}
        QMenu::item:selected {{ background-color: {theme.browser_item_selected}; color: {theme.background}; }}
        QScrollBar:vertical, QScrollBar:horizontal {{ background: {theme.scrollbar_background}; }}
        QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{ background: {theme.scrollbar_handle}; border-radius: 4px; }}
        QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{ background: {theme.scrollbar_handle_hover}; }}
        QStatusBar {{ background-color: {theme.panel_background}; color: {theme.foreground}; }}
        """

    def _load_saved_theme(self) -> str:
        saved = self._settings.value("theme", "dark")
        if isinstance(saved, str) and saved in THEMES:
            return saved
        return "dark"
