"""A button shaped like a cavity: a flat capsule with a small dot at the left end
(where the light goes in), like the cavities on the sample.

States: 'normal' (grey), 'saved' (green), 'selected' (blue).
"""
import tkinter as tk

from qdlutils.applications.qdlmove.style import ACCENT, BG, CARD, FONTS, LINE, TEXT

WIDTH, HEIGHT = 54, 20
FILL = {'normal': '#343B46', 'saved': '#2F6B4F', 'selected': ACCENT}
HOVER = {'normal': '#414A58', 'saved': '#3A8662', 'selected': '#7AB6FF'}


class CapsuleButton(tk.Canvas):

    def __init__(self, parent: tk.Misc, text: str, command):
        super().__init__(parent, width=WIDTH, height=HEIGHT, bg=CARD, highlightthickness=0, cursor='hand2')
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
        fill = (HOVER if self.hover else FILL)[self.state]
        middle = HEIGHT / 2
        # the capsule: a thick line with round ends, drawn twice (outline, then fill)
        self.create_line(HEIGHT / 2, middle, WIDTH - HEIGHT / 2, middle, width=HEIGHT - 2, capstyle='round', fill=LINE)
        self.create_line(HEIGHT / 2, middle, WIDTH - HEIGHT / 2, middle, width=HEIGHT - 4, capstyle='round', fill=fill)
        dark = self.state == 'selected'
        self.create_oval(6, middle - 3, 12, middle + 3, fill=BG if dark else TEXT, outline='')   # light-in dot
        self.create_text(WIDTH / 2 + 5, middle, text=self.text, font=FONTS['small'], fill=BG if dark else TEXT)
