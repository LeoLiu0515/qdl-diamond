"""An on/off switch with a label, used for "Arrow keys" (it replaces a tick box).

It works like a ttk.Checkbutton for the code in main.py: it has a `variable` (an IntVar, 1 = on)
and `config(command=...)` sets what to call after a click. When the program changes the variable
(for example, switching the other panel off), the switch redraws itself.
"""
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.style import ACCENT, ACCENT_HOVER, BG, HOVER, MUTED, RAISED, TEXT, hand

WIDTH, HEIGHT = 34, 20


class Switch(ttk.Frame):

    def __init__(self, parent: tk.Misc, variable: tk.IntVar, text: str):
        super().__init__(parent, style='Card.TFrame', cursor=hand(parent))
        self.variable = variable
        self.command = None
        self.hover = False
        self.canvas = tk.Canvas(self, width=WIDTH, height=HEIGHT, bg=BG, highlightthickness=0, cursor=hand(parent))
        self.canvas.pack(side=tk.LEFT)
        self.label = ttk.Label(self, text=text, style='Muted.TLabel', cursor=hand(parent))
        self.label.pack(side=tk.LEFT, padx=[8, 0])
        for widget in (self, self.canvas, self.label):
            widget.bind('<Button-1>', self.click)
            widget.bind('<Enter>', lambda event: self.set_hover(True))
            widget.bind('<Leave>', lambda event: self.set_hover(False))
        variable.trace_add('write', lambda *args: self.draw())
        self.draw()

    def configure(self, cnf=None, **kw):
        if 'command' in kw:
            self.command = kw.pop('command')
        if cnf or kw:
            return super().configure(cnf, **kw)

    config = configure

    def click(self, event=None):
        self.variable.set(0 if self.variable.get() else 1)
        if self.command:
            self.command()

    def set_hover(self, hover: bool):
        self.hover = hover
        self.draw()

    def draw(self):
        on = bool(self.variable.get())
        if on:
            track = ACCENT_HOVER if self.hover else ACCENT
        else:
            track = HOVER if self.hover else RAISED
        c, r = self.canvas, HEIGHT / 2
        c.delete('all')
        c.create_line(r, r, WIDTH - r, r, width=HEIGHT, capstyle='round', fill=track)     # the track
        knob_x = WIDTH - r if on else r
        c.create_oval(knob_x - r + 3, 3, knob_x + r - 3, HEIGHT - 3, fill=TEXT, outline='')  # the knob
        self.label.configure(foreground=TEXT if on else MUTED)
