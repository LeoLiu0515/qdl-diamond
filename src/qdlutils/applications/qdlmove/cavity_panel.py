"""The cavity part of the window: choose a set, click a cavity to go there.

Click a cavity   : select it and move the micros (x, y) and the piezo z there.
                   If the position was never saved it is a guess (see cavity_map.py);
                   with nothing to guess from, it only selects.
Save here        : remember where the stage is now as the selected cavity.
Edit layout      : say which cavities exist in each set (cavity_layout.py, layout.yaml).

Saved positions are kept in cavities.yaml, in the folder you start the program from.
"""
import logging
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_layout import Layout
from qdlutils.applications.qdlmove.cavity_map import CavityMap, display_name
from qdlutils.applications.qdlmove.layout_editor import LayoutEditor
from qdlutils.applications.qdlmove.style import TEXT, OK, WARN, ERROR, make_card

logger = logging.getLogger(__name__)

LAYOUT_FILE = 'layout.yaml'
CAVITY_FILE = 'cavities.yaml'
MAX_Z_JUMP_UM = 10.0     # a click will not move the piezo z by more than this at once (safety)


class CavityView():
    '''The widgets (no logic).'''

    def __init__(self, root_frame: tk.Frame):
        self.base_frame = make_card(root_frame, 'Cavities')

        top = ttk.Frame(self.base_frame, style='Card.TFrame')
        top.pack(side=tk.TOP, fill=tk.X)
        ttk.Label(top, text='Set').pack(side=tk.LEFT)
        self.set_box = ttk.Combobox(top, width=8, state='readonly')
        self.set_box.pack(side=tk.LEFT, padx=8)
        self.edit_button = ttk.Button(top, text='Edit layout')
        self.edit_button.pack(side=tk.RIGHT)

        self.grid_frame = ttk.Frame(self.base_frame, style='Card.TFrame')
        self.grid_frame.pack(side=tk.TOP, anchor='w', pady=12)

        bottom = ttk.Frame(self.base_frame, style='Card.TFrame')
        bottom.pack(side=tk.TOP, fill=tk.X)
        self.save_button = ttk.Button(bottom, text='Save here')
        self.save_button.pack(side=tk.LEFT)
        self.status = ttk.Label(bottom, text='Click a cavity to go there.', style='Status.TLabel',
                                wraplength=360, justify='left')
        self.status.pack(side=tk.LEFT, padx=12)

    def draw_grid(self, layout: Layout, set_name: str, on_click):
        """Draw one button per existing cavity. Returns {(row, column): button}."""
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        buttons = {}
        for column in range(1, layout.n_columns(set_name) + 1):
            ttk.Label(self.grid_frame, text=str(column), style='Muted.TLabel', anchor='center').grid(
                row=0, column=column)
        for r, row in enumerate(layout.rows(set_name), start=1):
            ttk.Label(self.grid_frame, text=row, style='Axis.TLabel').grid(row=r, column=0, padx=[0, 8])
            for column in range(1, layout.n_columns(set_name) + 1):
                if layout.exists(set_name, row, column):
                    button = ttk.Button(self.grid_frame, text=f'{column}', style='Cell.TButton',
                                        command=lambda row=row, column=column: on_click(row, column))
                    button.grid(row=r, column=column, padx=1, pady=1)
                    buttons[(row, column)] = button
        return buttons


class CavityControl():
    '''Connects the widgets to the layout, the cavity map and the existing axis controls.'''

    def __init__(self, parent, gui: CavityView):
        self.parent = parent          # the PositionControllerApplication
        self.gui = gui
        self.layout = Layout(LAYOUT_FILE)
        self.map = CavityMap(CAVITY_FILE)
        self.buttons = {}
        self.selected = None          # (row, column) of the selected cavity in the shown set
        logger.info(f'Layout is kept in {LAYOUT_FILE}, positions in {CAVITY_FILE} '
                    '(in the folder you started from).')

        self.gui.set_box.bind('<<ComboboxSelected>>', lambda event: self.show_set(self.gui.set_box.get()))
        self.gui.edit_button.config(command=self.edit_layout)
        self.gui.save_button.config(command=self.save_here)
        self.show_set(self.layout.set_names()[0])

    # ---------- what is shown ----------
    def show_set(self, set_name: str):
        self.gui.set_box['values'] = self.layout.set_names()
        self.gui.set_box.set(set_name)
        self.selected = None
        self.buttons = self.gui.draw_grid(self.layout, set_name, self.click)
        self.colour_buttons()

    def colour_buttons(self):
        set_name = self.gui.set_box.get()
        for (row, column), button in self.buttons.items():
            if (row, column) == self.selected:
                button.config(style='CellSelected.TButton')
            elif self.map.is_saved(set_name, row, column):
                button.config(style='CellSaved.TButton')
            else:
                button.config(style='Cell.TButton')

    def say(self, text: str, color: str = None):
        """Show a message. Color: OK (green), WARN (amber), ERROR (red)."""
        self.gui.status.config(text=text, foreground=color or TEXT)
        logger.info(text)

    def edit_layout(self):
        LayoutEditor(self.parent.root, self.layout, self.gui.set_box.get(), on_done=self.show_set)

    # ---------- where the stage is now ----------
    def current_position(self):
        """(x, y, z) as the window shows them (last value sent to each axis)."""
        positioners = self.parent.positioners
        return (positioners['MicroX'].last_write_value,
                positioners['MicroY'].last_write_value,
                positioners['PiezoZ'].last_write_value)

    # ---------- buttons ----------
    def save_here(self):
        if self.selected is None:
            self.say('Click the cavity you are at first, then press Save here.', ERROR)
            return
        set_name = self.gui.set_box.get()
        row, column = self.selected
        x, y, z = self.current_position()
        self.map.save_point(set_name, row, column, x, y, z)
        self.colour_buttons()
        self.say(f'Saved {display_name(set_name, row, column)}: x={x:.1f}, y={y:.1f}, z={z:.2f}', OK)

    def click(self, row: str, column: int):
        set_name = self.gui.set_box.get()
        self.selected = (row, column)
        self.colour_buttons()
        x, y, z, kind, message = self.map.lookup(set_name, row, column)
        if kind is None:
            self.say(message, WARN)          # nothing to go to; only selected
            return

        # Use the existing controls, so the window readouts update as usual.
        self.set_entry_and_move(self.parent.micros_application, 1, x)
        self.set_entry_and_move(self.parent.micros_application, 2, y)

        z_note = ''
        if z is not None:
            jump = abs(z - self.current_position()[2])
            if jump <= MAX_Z_JUMP_UM:
                self.set_entry_and_move(self.parent.piezos_application, 3, z)
            else:
                z_note = f' z NOT moved (would jump {jump:.1f} um, limit {MAX_Z_JUMP_UM:.0f}).'
        self.say(message + z_note, OK if kind == 'saved' and not z_note else WARN)
        self.parent.root.focus_set()

    @staticmethod
    def set_entry_and_move(axis_control, axis_number: int, value: float):
        entry = getattr(axis_control.gui, f'axis_{axis_number}_set_entry')
        entry.delete(0, 'end')
        entry.insert(0, f'{value:.2f}')
        getattr(axis_control, f'set_axis_{axis_number}')()
