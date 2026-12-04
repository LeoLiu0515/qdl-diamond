"""The cavity part of the window: pick a set, click a cavity to go there.

Click a set      : show the cavities of that set.
Click a cavity   : select it and move the micros (x, y) and the piezo z there.
                   If the position was never saved it is a guess (see cavity_map.py);
                   with nothing to guess from, it only selects.
Save here        : remember where the stage is now as the selected cavity.
Calibrate...     : a short guided tour that finds the few positions needed to guess all the others.

Saved positions are kept in cavities.yaml, in the folder you start the program from.
"""
import logging
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.calibration_wizard import CalibrationWizard
from qdlutils.applications.qdlmove.cavity_map import CavityMap, display_name
from qdlutils.applications.qdlmove.style import TEXT, OK, WARN, ERROR, make_card

logger = logging.getLogger(__name__)

CAVITY_FILE = 'cavities.yaml'
MAX_Z_JUMP_UM = 10.0     # a click will not move the piezo z by more than this at once (safety)


class CavityView():
    '''The widgets (no logic).'''

    def __init__(self, root_frame: tk.Frame):
        self.base_frame = make_card(root_frame, 'Cavities')

        ttk.Label(self.base_frame, text='Sets', style='Muted.TLabel').pack(side=tk.TOP, anchor='w')
        self.set_frame = ttk.Frame(self.base_frame, style='Card.TFrame')
        self.set_frame.pack(side=tk.TOP, anchor='w', pady=[2, 10])

        self.set_label = ttk.Label(self.base_frame, text='', style='Muted.TLabel')
        self.set_label.pack(side=tk.TOP, anchor='w')
        self.grid_frame = ttk.Frame(self.base_frame, style='Card.TFrame')
        self.grid_frame.pack(side=tk.TOP, anchor='w', pady=[2, 10])

        bottom = ttk.Frame(self.base_frame, style='Card.TFrame')
        bottom.pack(side=tk.TOP, fill=tk.X)
        self.save_button = ttk.Button(bottom, text='Save here')
        self.save_button.pack(side=tk.LEFT)
        self.calibrate_button = ttk.Button(bottom, text='Calibrate...', style='Accent.TButton')
        self.calibrate_button.pack(side=tk.LEFT, padx=8)
        self.status = ttk.Label(self.base_frame, text='Click a cavity to go there.', style='Status.TLabel',
                                wraplength=460, justify='left')
        self.status.pack(side=tk.TOP, anchor='w', pady=[10, 0])

    def draw_sets(self, set_names: list, n_columns: int, on_click):
        """One button per set, in rows of `n_columns`. Returns {set name: button}."""
        for widget in self.set_frame.winfo_children():
            widget.destroy()
        buttons = {}
        for index, name in enumerate(set_names):
            button = ttk.Button(self.set_frame, text=name, style='Cell.TButton', width=4,
                                command=lambda name=name: on_click(name))
            button.grid(row=index // n_columns, column=index % n_columns, padx=1, pady=1)
            buttons[name] = button
        return buttons

    def draw_cavities(self, rows: list, columns: list, exists, on_click):
        """One button per cavity that exists (exists(row, column) tells). Returns {(row letter, column): button}."""
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        buttons = {}
        for column in columns:
            ttk.Label(self.grid_frame, text=str(column), style='Muted.TLabel', anchor='center').grid(
                row=0, column=column)
        for r, row in enumerate(rows, start=1):
            ttk.Label(self.grid_frame, text=row, style='Axis.TLabel').grid(row=r, column=0, padx=[0, 8])
            for column in columns:
                if not exists(row, column):
                    continue                      # no cavity here: leave the cell empty
                button = ttk.Button(self.grid_frame, text=str(column), style='Cell.TButton', width=3,
                                    command=lambda row=row, column=column: on_click(row, column))
                button.grid(row=r, column=column, padx=1, pady=1)
                buttons[(row, column)] = button
        return buttons


class CavityControl():
    '''Connects the widgets to the cavity map and to the existing axis controls.'''

    def __init__(self, parent, gui: CavityView):
        self.parent = parent          # the PositionControllerApplication
        self.gui = gui
        self.map = CavityMap(CAVITY_FILE)
        self.set_name = None          # the set shown now
        self.selected = None          # (row, column) of the selected cavity in the shown set
        self.set_buttons = {}
        self.cavity_buttons = {}
        logger.info(f'Cavity positions are kept in {CAVITY_FILE} (in the folder you started from).')

        self.gui.save_button.config(command=self.save_here)
        self.gui.calibrate_button.config(command=self.calibrate)
        self.redraw(self.map.set_names()[0])

    # ---------- what is shown ----------
    def redraw(self, set_name: str = None):
        """Draw everything again (also after the sample size was changed)."""
        self.set_name = set_name or self.set_name
        if self.set_name not in self.map.set_names():
            self.set_name = self.map.set_names()[0]
        self.selected = None
        self.set_buttons = self.gui.draw_sets(self.map.set_names(), self.map.sample['set_columns'],
                                              self.click_set)
        self.gui.set_label.config(text=f'Cavities of set {self.set_name}')
        self.cavity_buttons = self.gui.draw_cavities(self.map.row_letters(), self.map.columns(), self.map.exists, self.click)
        self.colour_buttons()

    def colour_buttons(self):
        for name, button in self.set_buttons.items():
            if name == self.set_name:
                button.config(style='CellSelected.TButton')
            elif self.map.set_has_saved(name):
                button.config(style='CellSaved.TButton')
            else:
                button.config(style='Cell.TButton')
        for (row, column), button in self.cavity_buttons.items():
            if (row, column) == self.selected:
                button.config(style='CellSelected.TButton')
            elif self.map.is_saved(self.set_name, row, column):
                button.config(style='CellSaved.TButton')
            else:
                button.config(style='Cell.TButton')

    def say(self, text: str, color: str = None):
        """Show a message. Color: OK (green), WARN (amber), ERROR (red)."""
        self.gui.status.config(text=text, foreground=color or TEXT)
        logger.info(text)

    def calibrate(self):
        CalibrationWizard(self.parent.root, self)

    # ---------- where the stage is now ----------
    def current_position(self):
        """(x, y, z) as the window shows them (last value sent to each axis)."""
        positioners = self.parent.positioners
        return (positioners['MicroX'].last_write_value,
                positioners['MicroY'].last_write_value,
                positioners['PiezoZ'].last_write_value)

    # ---------- buttons ----------
    def save_cavity(self, set_name: str, row: str, column: int) -> str:
        """Save the position the stage is at now as this cavity. Returns a message."""
        x, y, z = self.current_position()
        self.map.save_point(set_name, row, column, x, y, z)
        self.colour_buttons()
        message = f'Saved {display_name(set_name, row, column)}: x={x:.1f}, y={y:.1f}, z={z:.2f}'
        self.say(message, OK)
        return message

    def save_here(self):
        if self.selected is None:
            self.say('Click the cavity you are at first, then press Save here.', ERROR)
            return
        self.save_cavity(self.set_name, *self.selected)

    def click_set(self, set_name: str):
        self.redraw(set_name)
        self.say(f'Showing set {set_name}.')

    def click(self, row: str, column: int):
        self.selected = (row, column)
        self.colour_buttons()
        x, y, z, kind, message = self.map.lookup(self.set_name, row, column)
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
