"""Colors, fonts and the window title. Everything about how the window LOOKS is in this one file.

The idea: a quiet instrument panel for a dark lab, in calm greys with one soft blue.
One surface, no boxes around things.
Groups are separated by space and by type, not by lines. Things you can press or type into
are slightly raised from the surface. One accent colour, used for the one thing that matters.
"""
import tkinter as tk
from tkinter import ttk, font as tkfont

APP_TITLE = 'QDL Cavity Navigator'

# Calm neutral greys and ONE soft blue. State is shown by brightness and that one blue, not by a
# rainbow: saved = blue tint, selected = solid blue, guessed = plain text. Only errors get a warm colour.
BG = '#141414'         # the window (and, on purpose, every panel: there are no cards)
CARD = BG
RAISED = '#333333'     # buttons and boxes you can use
HOVER = '#424242'
LINE = '#4A4A4A'       # the outline of the boxes you type in
FIELD = RAISED
EDGE = '#B4B4B4'
TEXT = '#F7F7F7'       # 17.2:1 on the window
MUTED = '#B4B4B4'      # 8.9:1 on the window
ACCENT = '#8FBAF2'     # the one colour: the main button, what is selected, you are here
ACCENT_HOVER = '#A9CCF8'
ACCENT_PRESSED = '#74A3E0'
ACCENT_TEXT = '#8FBAF2'   # the accent as text on the window (9.2:1)
ON_ACCENT = '#08101C'     # text on the accent colour (9.5:1)
OK = '#C4DBFA'         # saved: a light blue, as text (7.3:1 on its fill)
SAVED_FILL = '#2B4163'    # a saved cavity or set: a blue tint of the grey
SAVED_HOVER = '#365280'
OFF_PILL = '#4A4A4A'      # a cavity that is not the target, in the setup pictures
WARN = TEXT            # guessed: plain text (the word "guess" says it)
ERROR = '#FF9A92'      # could not do it (the only warm colour)
# the map of the sample
MAP_SET_FILL = '#1C1C1C'
MAP_SET_LINE = '#505050'
MAP_DOT = '#9A9A9A'
MAP_DOT_ROUGH = '#5E5E5E'
MAP_SAVED = '#FFFFFF'     # saved cavities are the brightest dots

FONTS = {}             # kept here so Tk does not throw the fonts away


def apply_style(root: tk.Misc) -> None:
    root.configure(bg=BG)

    base = tkfont.nametofont('TkDefaultFont')
    base.configure(size=12)
    family = base.actual('family')
    FONTS['normal'] = base
    FONTS['bold'] = tkfont.Font(family=family, size=12, weight='bold')
    FONTS['small'] = tkfont.Font(family=family, size=10)
    FONTS['big'] = tkfont.Font(family=family, size=15, weight='bold')
    FONTS['number'] = tkfont.Font(family=family, size=21)          # the position numbers
    FONTS['title'] = tkfont.Font(family=family, size=20, weight='bold')

    s = ttk.Style(root)
    s.theme_use('clam')
    flat = dict(bordercolor=BG, lightcolor=BG, darkcolor=BG)
    s.configure('.', background=BG, foreground=TEXT, fieldbackground=RAISED, troughcolor=RAISED,
                font=base, **flat)

    # Frames and text
    s.configure('Window.TFrame', background=BG)
    s.configure('Card.TFrame', background=BG)
    s.configure('Section.TLabel', background=BG, foreground=TEXT, font=FONTS['bold'])
    s.configure('Muted.TLabel', background=BG, foreground=MUTED, font=FONTS['small'])
    s.configure('Axis.TLabel', background=BG, foreground=MUTED, font=FONTS['bold'])
    s.configure('Status.TLabel', background=BG, foreground=MUTED)
    s.configure('Now.TLabel', background=BG, foreground=TEXT, font=FONTS['number'])

    # Buttons: raised, no outline. The main one is accent blue. "Quiet" ones are just coloured text.
    s.configure('TButton', background=RAISED, foreground=TEXT, padding=(14, 6), relief='flat',
                focuscolor=RAISED, bordercolor=RAISED, lightcolor=RAISED, darkcolor=RAISED)
    s.map('TButton', background=[('active', HOVER), ('pressed', LINE)],
          bordercolor=[('active', HOVER)], lightcolor=[('active', HOVER)], darkcolor=[('active', HOVER)])
    s.configure('Accent.TButton', background=ACCENT, foreground=ON_ACCENT, font=FONTS['bold'],
                padding=(16, 8), focuscolor=ACCENT, bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT)
    s.map('Accent.TButton', background=[('active', ACCENT_HOVER), ('pressed', ACCENT_PRESSED)],
          bordercolor=[('active', ACCENT_HOVER)], lightcolor=[('active', ACCENT_HOVER)],
          darkcolor=[('active', ACCENT_HOVER)], foreground=[('disabled', MUTED)])
    s.configure('Quiet.TButton', background=BG, foreground=ACCENT_TEXT, padding=(10, 6), focuscolor=BG, **flat)
    s.map('Quiet.TButton', background=[('active', RAISED)], bordercolor=[('active', RAISED)],
          lightcolor=[('active', RAISED)], darkcolor=[('active', RAISED)])
    # Buttons of the sets grid: small tiles; saved ones are tinted blue, the shown one is solid blue
    s.configure('Cell.TButton', padding=(0, 6), anchor='center')
    s.configure('CellSaved.TButton', padding=(0, 6), anchor='center', background=SAVED_FILL, foreground=OK,
                bordercolor=SAVED_FILL, lightcolor=SAVED_FILL, darkcolor=SAVED_FILL)
    s.map('CellSaved.TButton', background=[('active', SAVED_HOVER)])
    s.configure('CellSelected.TButton', padding=(0, 6), anchor='center', background=ACCENT, foreground=ON_ACCENT,
                font=FONTS['bold'], bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT)
    s.map('CellSelected.TButton', background=[('active', ACCENT_HOVER)])

    # Boxes you type in: filled, no outline; a thin accent outline only while typing
    s.configure('TEntry', fieldbackground=RAISED, foreground=TEXT, insertcolor=TEXT, padding=(8, 6),
                bordercolor=LINE, lightcolor=LINE, darkcolor=LINE)
    s.map('TEntry', bordercolor=[('focus', ACCENT)], lightcolor=[('focus', ACCENT)],
          darkcolor=[('focus', ACCENT)], fieldbackground=[('readonly', RAISED)])
    s.configure('TSpinbox', fieldbackground=RAISED, foreground=TEXT, arrowcolor=TEXT, background=RAISED,
                bordercolor=RAISED, lightcolor=RAISED, darkcolor=RAISED, padding=(8, 6))

    # Tick boxes: dark, blue when ticked
    s.configure('TCheckbutton', background=BG, foreground=MUTED, indicatorbackground=RAISED,
                indicatorforeground=ON_ACCENT, upperbordercolor=RAISED, lowerbordercolor=RAISED,
                indicatorsize=15, focuscolor=BG)
    s.map('TCheckbutton', indicatorbackground=[('selected', ACCENT), ('active', HOVER)],
          indicatorforeground=[('selected', ON_ACCENT)], background=[('active', BG)],
          foreground=[('active', TEXT)])


def make_card(parent: tk.Misc, title: str) -> ttk.Frame:
    """A titled group. Returns the inner frame; put your widgets in it. (No box is drawn.)"""
    outer = ttk.Frame(parent, style='Window.TFrame')
    outer.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=[0, 22])
    if title:
        ttk.Label(outer, text=title, style='Section.TLabel').pack(side=tk.TOP, anchor='w', pady=[0, 8])
    card = ttk.Frame(outer, style='Card.TFrame')
    card.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
    return card
