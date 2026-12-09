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
# rainbow: saved = dark blue, selected = the accent blue, guessed = plain text. Only errors get a warm colour.
BG = '#0A0A0A'         # the window (and, on purpose, every panel: there are no cards)
CARD = BG
RAISED = '#3C3C3C'     # buttons and boxes you can use
HOVER = '#505050'
LINE = '#6E6E6E'       # the outline of the boxes you type in (3.9:1)
FIELD = RAISED
FIELD_BG = '#262626'   # the boxes you type in: a quiet step up from the window, no outline until you type
EDGE = '#C0C0C0'
TEXT = '#FFFFFF'       # 19.8:1 on the window
MUTED = '#C0C0C0'      # 10.9:1 on the window
ACCENT = '#1F6FEB'     # the one colour (a deep blue, not a pastel): the main button, what is selected, you are here
ACCENT_HOVER = '#388BFD'
ACCENT_PRESSED = '#1658B8'
ACCENT_TEXT = MUTED_TEXT = '#B4B4B4'   # quiet buttons (Set, Back, Skip) are grey text: blue is kept for what matters
QUIET_HOVER = '#1A1A1A'   # behind a quiet button while the mouse is on it
ON_ACCENT = '#FFFFFF'     # text on the accent colour (4.6:1)
OK = '#FFFFFF'         # saved: white text on a deep blue (8.3:1)
SAVED_FILL = '#123463'    # a saved cavity or set: a blue tint of the grey
SAVED_HOVER = '#1B4A8C'
OFF_PILL = '#5A5A5A'      # a cavity that is not the target, in the setup pictures
WARN = TEXT            # guessed: plain text (the word "guess" says it)
ERROR = '#FF9A92'      # could not do it (the only warm colour)
# the map of the sample
MAP_SET_FILL = '#161616'
MAP_SET_LINE = '#444444'
MAP_DOT = '#707070'
MAP_DOT_HERE = '#BDBDBD'    # the cavities of the set the stage is in
MAP_DOT_ROUGH = '#484848'
MAP_SAVED = '#2F81F7'     # saved cavities on the map (the marker is white, so they never look alike)
MAP_MARKER = '#FFFFFF'     # saved cavities are the brightest dots

FONTS = {}             # kept here so Tk does not throw the fonts away


def apply_style(root: tk.Misc) -> None:
    root.configure(bg=BG)
    root.option_add('*TButton.cursor', hand(root))       # every button shows the system's pointing hand

    base = tkfont.nametofont('TkDefaultFont')
    base.configure(size=12)
    family = base.actual('family')
    FONTS['normal'] = base
    FONTS['bold'] = tkfont.Font(family=family, size=12, weight='bold')
    FONTS['small'] = tkfont.Font(family=family, size=10)
    FONTS['big'] = tkfont.Font(family=family, size=15, weight='bold')
    FONTS['number'] = tkfont.Font(family=family, size=18)          # the position numbers
    FONTS['heading'] = tkfont.Font(family=family, size=11, weight='bold')   # the three column headings
    FONTS['title'] = tkfont.Font(family=family, size=17, weight='bold')
    FONTS['hero'] = tkfont.Font(family=family, size=30, weight='bold')      # the picked cavity's name

    s = ttk.Style(root)
    s.theme_use('clam')
    flat = dict(bordercolor=BG, lightcolor=BG, darkcolor=BG)
    s.configure('.', background=BG, foreground=TEXT, fieldbackground=RAISED, troughcolor=RAISED,
                font=base, **flat)

    # Frames and text
    s.configure('Window.TFrame', background=BG)
    s.configure('Card.TFrame', background=BG)
    s.configure('Heading.TLabel', background=BG, foreground=MUTED, font=FONTS['heading'])
    s.configure('Section.TLabel', background=BG, foreground=TEXT, font=FONTS['bold'])
    s.configure('Muted.TLabel', background=BG, foreground=MUTED, font=FONTS['small'])
    s.configure('Axis.TLabel', background=BG, foreground=MUTED, font=FONTS['bold'])
    s.configure('Status.TLabel', background=BG, foreground=MUTED)
    s.configure('Now.TLabel', background=BG, foreground=TEXT, font=FONTS['number'])
    s.configure('Hero.TLabel', background=BG, foreground=TEXT, font=FONTS['hero'])
    s.configure('Title.TLabel', background=BG, foreground=TEXT, font=FONTS['title'])

    # Buttons: raised, no outline. The main one is accent blue. "Quiet" ones are just coloured text.
    s.configure('TButton', background=RAISED, foreground=TEXT, padding=(14, 6), relief='flat',
                focuscolor=RAISED, bordercolor=RAISED, lightcolor=RAISED, darkcolor=RAISED)
    s.map('TButton', background=[('active', HOVER), ('pressed', LINE)],
          bordercolor=[('active', HOVER)], lightcolor=[('active', HOVER)], darkcolor=[('active', HOVER)])
    s.configure('Accent.TButton', background=ACCENT, foreground=ON_ACCENT, font=FONTS['bold'],
                padding=(16, 8), focuscolor=ACCENT, bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT)
    s.map('Accent.TButton', background=[('active', ACCENT_HOVER), ('pressed', ACCENT_PRESSED)],
          bordercolor=[('active', ACCENT_HOVER)], lightcolor=[('active', ACCENT_HOVER)],
          darkcolor=[('active', ACCENT_HOVER), ('disabled', RAISED)], foreground=[('disabled', MUTED)])
    s.map('Accent.TButton', background=[('disabled', RAISED), ('pressed', ACCENT_PRESSED), ('active', ACCENT_HOVER)],
          bordercolor=[('disabled', RAISED), ('active', ACCENT_HOVER)],
          lightcolor=[('disabled', RAISED), ('active', ACCENT_HOVER)])
    s.configure('Quiet.TButton', background=BG, foreground=ACCENT_TEXT, padding=(10, 6), focuscolor=BG, **flat)
    s.map('Quiet.TButton', background=[('active', QUIET_HOVER)], bordercolor=[('active', QUIET_HOVER)],
          lightcolor=[('active', QUIET_HOVER)], darkcolor=[('active', QUIET_HOVER)],
          foreground=[('active', TEXT)])
    # On the start screen's cards
    s.configure('Card.TLabel', background='#141414', foreground=MUTED, font=FONTS['small'])
    s.configure('Card.TCombobox', fieldbackground=FIELD_BG, background=RAISED, foreground=TEXT, arrowcolor=TEXT,
                bordercolor=FIELD_BG, lightcolor=FIELD_BG, darkcolor=FIELD_BG, padding=(8, 5),
                selectbackground=FIELD_BG, selectforeground=TEXT)
    s.map('Card.TCombobox', fieldbackground=[('readonly', FIELD_BG)], foreground=[('readonly', TEXT)],
          selectbackground=[('readonly', FIELD_BG)], selectforeground=[('readonly', TEXT)],
          background=[('active', HOVER), ('readonly', RAISED)], bordercolor=[('focus', ACCENT)])
    root.option_add('*TCombobox*Listbox.background', '#1E1E1E')       # the list that drops down
    root.option_add('*TCombobox*Listbox.foreground', TEXT)
    root.option_add('*TCombobox*Listbox.selectBackground', ACCENT)
    root.option_add('*TCombobox*Listbox.selectForeground', TEXT)
    root.option_add('*TCombobox*Listbox.font', FONTS['normal'])
    # Link buttons: grey text with no inset, so they line up with the text above them
    s.configure('Link.TButton', background=BG, foreground=MUTED_TEXT, padding=(0, 6), focuscolor=BG, width=0,
                anchor='w', **flat)
    s.map('Link.TButton', background=[('active', BG)], bordercolor=[('active', BG)],
          lightcolor=[('active', BG)], darkcolor=[('active', BG)], foreground=[('active', TEXT)])
    # Buttons of the sets grid: small tiles; saved ones are deep blue, the shown one is bright blue
    s.configure('Cell.TButton', padding=(0, 6), anchor='center')
    s.configure('CellSaved.TButton', padding=(0, 6), anchor='center', background=SAVED_FILL, foreground=OK,
                bordercolor=SAVED_FILL, lightcolor=SAVED_FILL, darkcolor=SAVED_FILL)
    s.map('CellSaved.TButton', background=[('active', SAVED_HOVER)])
    s.configure('CellSelected.TButton', padding=(0, 6), anchor='center', background=ACCENT, foreground=ON_ACCENT,
                font=FONTS['bold'], bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT)
    s.map('CellSelected.TButton', background=[('active', ACCENT_HOVER)])

    # Boxes you type in: filled, no outline; a thin accent outline only while typing
    s.configure('TEntry', fieldbackground=FIELD_BG, foreground=TEXT, insertcolor=TEXT, padding=(8, 4),
                bordercolor=FIELD_BG, lightcolor=FIELD_BG, darkcolor=FIELD_BG)
    s.map('TEntry', bordercolor=[('focus', ACCENT)], lightcolor=[('focus', ACCENT)],
          darkcolor=[('focus', ACCENT)], fieldbackground=[('readonly', FIELD_BG)])
    s.configure('TSpinbox', fieldbackground=RAISED, foreground=TEXT, arrowcolor=TEXT, background=RAISED,
                bordercolor=RAISED, lightcolor=RAISED, darkcolor=RAISED, padding=(8, 6))

    # Tick boxes: dark, blue when ticked
    s.configure('TCheckbutton', background=BG, foreground=MUTED, indicatorbackground=RAISED,
                indicatorforeground=ON_ACCENT, upperbordercolor=RAISED, lowerbordercolor=RAISED,
                indicatorsize=15, focuscolor=BG)
    s.map('TCheckbutton', indicatorbackground=[('selected', ACCENT), ('active', HOVER)],
          indicatorforeground=[('selected', ON_ACCENT)], background=[('active', BG)],
          foreground=[('active', TEXT)])


def hand(widget: tk.Misc) -> str:
    """The system's own pointing-hand pointer: 'pointinghand' on a Mac; on Windows 'hand2' is the Windows hand."""
    return 'pointinghand' if widget.tk.call('tk', 'windowingsystem') == 'aqua' else 'hand2'


def rounded_rectangle(canvas, x1, y1, x2, y2, radius, **options):
    """A rectangle with rounded corners, drawn on a canvas."""
    points = [x1 + radius, y1, x2 - radius, y1, x2, y1, x2, y1 + radius, x2, y2 - radius, x2, y2,
              x2 - radius, y2, x1 + radius, y2, x1, y2, x1, y2 - radius, x1, y1 + radius, x1, y1]
    return canvas.create_polygon(points, smooth=True, **options)


def make_card(parent: tk.Misc, title: str, expand: bool = True) -> ttk.Frame:
    """A titled group. Returns the inner frame; put your widgets in it. (No box is drawn.)
    expand=False keeps it only as tall as its contents (no empty space below it)."""
    outer = ttk.Frame(parent, style='Window.TFrame')
    outer.pack(side=tk.TOP, fill=tk.BOTH if expand else tk.X, expand=expand, pady=[0, 28])
    if title:
        ttk.Label(outer, text=title, style='Section.TLabel').pack(side=tk.TOP, anchor='w', pady=[0, 8])
    card = ttk.Frame(outer, style='Card.TFrame')
    card.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
    return card
