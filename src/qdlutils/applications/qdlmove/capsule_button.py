"""A button shaped like a cavity: a flat capsule with a small dot at the left end
(where the light goes in), like the cavities on the sample.

States: 'normal' (grey), 'saved' (blue tint), 'selected' (solid blue).
"""
import tkinter as tk

from qdlutils.applications.qdlmove.style import (ACCENT, ACCENT_HOVER, BG, FONTS, HOVER, MUTED, OK, ON_ACCENT, RAISED,
                                                 SAVED_FILL, SAVED_HOVER, TEXT)

WIDTH, HEIGHT = 58, 22
FILL = {'normal': RAISED, 'saved': SAVED_FILL, 'selected': ACCENT}
HOVER_FILL = {'normal': HOVER, 'saved': SAVED_HOVER, 'selected': ACCENT_HOVER}
INK = {'normal': TEXT, 'saved': OK, 'selected': ON_ACCENT}
DOT = {'normal': MUTED, 'saved': OK, 'selected': ON_ACCENT}


class CapsuleButton(tk.Canvas):

    def __init__(self, parent: tk.Misc, text: str, command):
        super().__init__(parent, width=WIDTH, height=HEIGHT, bg=BG, highlightthickness=0, cursor='hand2')
        self.text = text
        self.command = command
        self.state = 'normal'
        self.hover = False
        self.bind('<Button-1>', lambda event: self.invoke())
        self.bind('<Enter>', lambda event: self.set_hover(True))
        self.bind('<Leave>', lambda event: self.set_hover(False))
        self.draw()

    def invoke(self):
        self.command()

    def set_state(self, state: str):
        self.state = state
        self.draw()

    def set_hover(self, hover: bool):
        self.hover = hover
        self.draw()

    def draw(self):
        self.delete('all')
        fill = (HOVER_FILL if self.hover else FILL)[self.state]
        middle = HEIGHT / 2
        # the capsule: a thick line with round ends
        self.create_line(HEIGHT / 2, middle, WIDTH - HEIGHT / 2, middle, width=HEIGHT - 2, capstyle='round', fill=fill)
        self.create_oval(7, middle - 2.5, 12, middle + 2.5, fill=DOT[self.state], outline='')      # light-in dot
        self.create_text(WIDTH / 2 + 5, middle, text=self.text, font=FONTS['small'], fill=INK[self.state])
