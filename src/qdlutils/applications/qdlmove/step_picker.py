"""Three quick choices for the Step size of a group of axes (Micros: 10 50 100, Piezos: 0.1 0.5 1).

Clicking one sets the Step of every axis in the group at once (X and Y, and Z for the piezos). The
Step boxes can still be typed in; the choice that matches what is in the boxes is lit up (blue), and
none is lit while a different number is typed.
"""
import tkinter as tk

from qdlutils.applications.qdlmove.style import ACCENT, ACCENT_HOVER, BG, FONTS, HOVER, ON_ACCENT, RAISED, TEXT, hand, rounded_rectangle

SEGMENT_WIDTH, HEIGHT, GAP = 46, 26, 4


class StepPicker(tk.Canvas):

    def __init__(self, parent: tk.Misc, values: list, on_pick):
        width = len(values) * SEGMENT_WIDTH + (len(values) - 1) * GAP
        super().__init__(parent, width=width, height=HEIGHT, bg=BG, highlightthickness=0, cursor=hand(parent))
        self.values = list(values)
        self.on_pick = on_pick               # called with the chosen number
        self.selected = None                 # index of the lit choice
        self.hover = None
        self.bind('<Button-1>', self.click)
        self.bind('<Motion>', lambda event: self.set_hover(self.segment_at(event.x)))
        self.bind('<Leave>', lambda event: self.set_hover(None))
        self.draw()

    @staticmethod
    def label(value) -> str:
        return f'{value:g}'                  # 10 -> '10', 0.5 -> '0.5'

    def segment_at(self, x: int):
        index = x // (SEGMENT_WIDTH + GAP)
        inside = x % (SEGMENT_WIDTH + GAP) < SEGMENT_WIDTH
        return index if inside and 0 <= index < len(self.values) else None

    def click(self, event):
        index = self.segment_at(event.x)
        if index is not None:
            self.on_pick(self.values[index])

    def set_hover(self, index):
        if index != self.hover:
            self.hover = index
            self.draw()

    def select_value(self, value):
        """Light up the choice equal to `value` (None, or a number that is not a choice: no light)."""
        index = next((i for i, v in enumerate(self.values) if value is not None and abs(v - value) < 1e-9), None)
        if index != self.selected:
            self.selected = index
            self.draw()

    def draw(self):
        self.delete('all')
        for i, value in enumerate(self.values):
            x = i * (SEGMENT_WIDTH + GAP)
            on = i == self.selected
            fill = (ACCENT_HOVER if i == self.hover else ACCENT) if on else (HOVER if i == self.hover else RAISED)
            rounded_rectangle(self, x, 0, x + SEGMENT_WIDTH, HEIGHT, 6, fill=fill)
            self.create_text(x + SEGMENT_WIDTH / 2, HEIGHT / 2, text=self.label(value), fill=ON_ACCENT if on else TEXT,
                             font=FONTS['bold'] if on else FONTS['small'])
