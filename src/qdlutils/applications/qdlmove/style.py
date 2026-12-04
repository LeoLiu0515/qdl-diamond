"""Colors, fonts and the window title for the cavity navigator window (dark theme).

Everything about how the window LOOKS is in this one file.
"""
import tkinter as tk
from tkinter import ttk, font as tkfont

APP_TITLE = 'QDL Cavity Navigator (test build)'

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
    FONTS['bold'] = tkfont.Font(font=base, weight='bold')
    FONTS['title'] = tkfont.Font(font=base, size=18, weight='bold')
    FONTS['big'] = tkfont.Font(font=base, size=13, weight='bold')
    FONTS['small'] = tkfont.Font(font=base, size=9)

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
    s.configure('Card.TFrame', background=CARD)
    s.configure('Card.TLabelframe', background=CARD, bordercolor=LINE, relief='solid', borderwidth=1)
    s.configure('Card.TLabelframe.Label', background=CARD, foreground=TEXT, font=FONTS['big'])

    s.configure('Title.TLabel', background=BG, foreground=TEXT, font=FONTS['title'])
    s.configure('Subtitle.TLabel', background=BG, foreground=MUTED, font=FONTS['small'])
    s.configure('Badge.TLabel', background=WARN, foreground=BG, font=FONTS['small'], padding=(6, 1))
    s.configure('Muted.TLabel', background=CARD, foreground=MUTED, font=FONTS['small'])
    s.configure('Axis.TLabel', background=CARD, foreground=TEXT, font=FONTS['bold'])
    s.configure('Status.TLabel', background=CARD, foreground=MUTED)

    s.configure('TButton', background='#343B46', foreground=TEXT, bordercolor=LINE, padding=(10, 4))
    s.map('TButton', background=[('active', '#414A58'), ('pressed', '#2E343D')])
    s.configure('Accent.TButton', background=ACCENT, foreground=BG, font=FONTS['bold'])
    s.map('Accent.TButton', background=[('active', '#7AB6FF'), ('pressed', '#3C86E6')])

    s.configure('TEntry', fieldbackground=FIELD, foreground=TEXT, insertcolor=TEXT,
                bordercolor=LINE, padding=3)
    s.map('TEntry', fieldbackground=[('readonly', '#1A1F25')], foreground=[('readonly', TEXT)],
          bordercolor=[('focus', ACCENT)])
    s.configure('Now.TEntry', font=FONTS['big'])
    s.configure('TCombobox', fieldbackground=FIELD, foreground=TEXT, background='#343B46',
                arrowcolor=TEXT, bordercolor=LINE, padding=3)
    s.map('TCombobox', bordercolor=[('focus', ACCENT)], fieldbackground=[('readonly', FIELD)])

    s.configure('TCheckbutton', background=CARD, foreground=TEXT, indicatorcolor=FIELD)
    s.map('TCheckbutton', indicatorcolor=[('selected', ACCENT)], background=[('active', CARD)])
