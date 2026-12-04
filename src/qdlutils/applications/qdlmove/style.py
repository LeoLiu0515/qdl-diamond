"""Colors, fonts and the window title for the cavity navigator window (dark theme).

Everything about how the window LOOKS is in this one file.
"""
import tkinter as tk
from tkinter import ttk, font as tkfont

APP_TITLE = 'QDL Cavity Navigator'

BG = '#1E2227'       # window background
CARD = '#272C34'     # panels
FIELD = '#14181D'    # text boxes
LINE = '#3A414C'     # thin borders
TEXT = '#E6E9EE'
MUTED = '#9AA4B2'
ACCENT = '#4F9DFF'
OK = '#5FD38D'       # green: saved / done
WARN = '#F5B14C'     # amber: guessed, check it
ERROR = '#FF6B6B'    # red: could not do it

FONTS = {}           # kept here so Tk does not throw the fonts away


def apply_style(root: tk.Misc) -> None:
    root.configure(bg=BG)

    base = tkfont.nametofont('TkDefaultFont')
    base.configure(size=11)
    FONTS['normal'] = base
    family = base.actual('family')
    FONTS['bold'] = tkfont.Font(family=family, size=11, weight='bold')
    FONTS['title'] = tkfont.Font(family=family, size=20, weight='bold')
    FONTS['big'] = tkfont.Font(family=family, size=14, weight='bold')
    FONTS['small'] = tkfont.Font(family=family, size=10)

    # Drop-down list of the name box
    root.option_add('*TCombobox*Listbox.background', FIELD)
    root.option_add('*TCombobox*Listbox.foreground', TEXT)
    root.option_add('*TCombobox*Listbox.selectBackground', ACCENT)
    root.option_add('*TCombobox*Listbox.selectForeground', BG)

    s = ttk.Style(root)
    s.theme_use('clam')
    s.configure('.', background=CARD, foreground=TEXT, fieldbackground=FIELD,
                bordercolor=LINE, lightcolor=CARD, darkcolor=CARD, font=base)

    s.configure('Window.TFrame', background=BG)
    s.configure('Card.TFrame', background=CARD, bordercolor=LINE, relief='solid', borderwidth=1)
    s.configure('Section.TLabel', background=BG, foreground=TEXT, font=FONTS['bold'])

    s.configure('Muted.TLabel', background=CARD, foreground=MUTED, font=FONTS['small'])
    s.configure('Axis.TLabel', background=CARD, foreground=TEXT, font=FONTS['bold'])
    s.configure('Status.TLabel', background=CARD, foreground=MUTED)

    s.configure('TButton', background='#343B46', foreground=TEXT, bordercolor=LINE, padding=(10, 4), focuscolor=CARD)
    s.map('TButton', background=[('active', '#414A58'), ('pressed', '#2E343D')])
    # Arrow pad, step choices (segmented control) and the small "Coordinates" link
    s.configure('Pad.TButton', padding=(0, 6), anchor='center', font=FONTS['big'])
    s.configure('Seg.TButton', padding=(8, 4), anchor='center')
    s.configure('SegOn.TButton', padding=(8, 4), anchor='center', background=ACCENT, foreground=BG,
                font=FONTS['bold'])
    s.map('SegOn.TButton', background=[('active', '#7AB6FF')])
    s.configure('Link.TButton', background=CARD, foreground=MUTED, borderwidth=0, padding=(0, 2), anchor='w')
    s.map('Link.TButton', foreground=[('active', TEXT)], background=[('active', CARD)])
    s.configure('Here.TLabel', background=CARD, foreground=TEXT, font=FONTS['title'])
    s.configure('Accent.TButton', background=ACCENT, foreground=BG, font=FONTS['bold'], focuscolor=ACCENT)
    s.map('Accent.TButton', background=[('active', '#7AB6FF'), ('pressed', '#3C86E6')])

    # Buttons of the cavity grid: normal, saved (green), selected (blue)
    s.configure('Cell.TButton', padding=(0, 2), anchor='center')
    s.configure('CellSaved.TButton', padding=(0, 2), anchor='center', background='#2F6B4F')
    s.map('CellSaved.TButton', background=[('active', '#3A8662')])
    s.configure('CellSelected.TButton', padding=(0, 2), anchor='center',
                background=ACCENT, foreground=BG, font=FONTS['bold'])
    s.map('CellSelected.TButton', background=[('active', '#7AB6FF')])

    s.configure('TEntry', fieldbackground=FIELD, foreground=TEXT, insertcolor=TEXT,
                bordercolor=LINE, padding=3)
    s.map('TEntry', fieldbackground=[('readonly', '#1A1F25')], foreground=[('readonly', TEXT)],
          bordercolor=[('focus', ACCENT)])
    s.configure('Now.TLabel', background=CARD, foreground=TEXT, font=FONTS['big'])
    s.configure('TCombobox', fieldbackground=FIELD, foreground=TEXT, background='#343B46',
                arrowcolor=TEXT, bordercolor=LINE, padding=3)
    s.map('TCombobox', bordercolor=[('focus', ACCENT)], fieldbackground=[('readonly', FIELD)])

    s.configure('TSpinbox', fieldbackground=FIELD, foreground=TEXT, arrowcolor=TEXT, background='#343B46',
                bordercolor=LINE, padding=3)
    s.configure('TCheckbutton', background=CARD, foreground=TEXT, indicatorcolor=FIELD)
    s.map('TCheckbutton', indicatorcolor=[('selected', ACCENT)], background=[('active', CARD)])


def make_card(parent: tk.Misc, title: str) -> ttk.Frame:
    """A titled panel. Returns the inner frame; put your widgets in it."""
    outer = ttk.Frame(parent, style='Window.TFrame')
    outer.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=[0, 12])
    if title:
        ttk.Label(outer, text=title, style='Section.TLabel').pack(side=tk.TOP, anchor='w', pady=[0, 4])
    card = ttk.Frame(outer, style='Card.TFrame', padding=14)
    card.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
    return card
