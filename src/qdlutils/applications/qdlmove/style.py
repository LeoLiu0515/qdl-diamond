"""Colors, fonts and the window title for the cavity navigator window (dark theme).

Everything about how the window LOOKS is in this one file.
"""
import tkinter as tk
from tkinter import ttk, font as tkfont

APP_TITLE = 'QDL Cavity Navigator'

BG = '#1E2227'       # window background
CARD = '#272C34'     # panels
FIELD = '#14181D'    # text boxes
LINE = '#3A414C'     # faint lines
EDGE = '#6E7A8E'     # the outline of things you can use (buttons, boxes): 3.2:1 on the panel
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
    s.configure('Card.TFrame', background=CARD, relief='flat', borderwidth=0)
    s.configure('Section.TLabel', background=BG, foreground=TEXT, font=FONTS['bold'])

    s.configure('Muted.TLabel', background=CARD, foreground=MUTED, font=FONTS['small'])
    s.configure('Axis.TLabel', background=CARD, foreground=TEXT, font=FONTS['bold'])
    s.configure('Status.TLabel', background=CARD, foreground=MUTED)

    s.configure('TButton', background='#3A4250', foreground=TEXT, bordercolor=EDGE, padding=(10, 4), focuscolor='#3A4250')
    s.map('TButton', background=[('active', '#4A5465'), ('pressed', '#2E343D')])
    s.configure('Accent.TButton', background=ACCENT, foreground=BG, font=FONTS['bold'], focuscolor=ACCENT, bordercolor=ACCENT)
    s.map('Accent.TButton', background=[('active', '#7AB6FF'), ('pressed', '#3C86E6')])

    # Buttons of the cavity grid: normal, saved (green), selected (blue)
    s.configure('Cell.TButton', padding=(0, 2), anchor='center')
    s.configure('CellSaved.TButton', padding=(0, 2), anchor='center', background='#2F6B4F')
    s.map('CellSaved.TButton', background=[('active', '#3A8662')])
    s.configure('CellSelected.TButton', padding=(0, 2), anchor='center',
                background=ACCENT, foreground=BG, font=FONTS['bold'])
    s.map('CellSelected.TButton', background=[('active', '#7AB6FF')])

    s.configure('TEntry', fieldbackground=FIELD, foreground=TEXT, insertcolor=TEXT,
                bordercolor=EDGE, padding=3)
    s.map('TEntry', fieldbackground=[('readonly', '#1A1F25')], foreground=[('readonly', TEXT)],
          bordercolor=[('focus', ACCENT)])
    s.configure('Now.TLabel', background=CARD, foreground=TEXT, font=FONTS['big'])
    s.configure('TCombobox', fieldbackground=FIELD, foreground=TEXT, background='#3A4250',
                arrowcolor=TEXT, bordercolor=EDGE, padding=3)
    s.map('TCombobox', bordercolor=[('focus', ACCENT)], fieldbackground=[('readonly', FIELD)])

    s.configure('TSpinbox', fieldbackground=FIELD, foreground=TEXT, arrowcolor=TEXT, background='#343B46',
                bordercolor=LINE, padding=3)
    s.configure('TCheckbutton', background=CARD, foreground=TEXT, indicatorbackground=FIELD,
                indicatorforeground=BG, upperbordercolor=EDGE, lowerbordercolor=EDGE, indicatorsize=14)
    s.map('TCheckbutton', indicatorbackground=[('selected', ACCENT), ('active', '#2A3038')],
          indicatorforeground=[('selected', BG)], background=[('active', CARD)])


def make_card(parent: tk.Misc, title: str) -> ttk.Frame:
    """A titled panel. Returns the inner frame; put your widgets in it."""
    outer = ttk.Frame(parent, style='Window.TFrame')
    outer.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=[0, 12])
    if title:
        ttk.Label(outer, text=title, style='Section.TLabel').pack(side=tk.TOP, anchor='w', pady=[0, 4])
    card = ttk.Frame(outer, style='Card.TFrame', padding=14)
    card.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
    return card
