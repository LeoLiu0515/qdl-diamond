"""The "Cavities" part of the qdlmove window: pick a cavity name, press Go, or Save here.

Go   : move the micros (x, y) and the piezo z to that cavity.
       If the cavity was never saved, the position is a guess (see cavity_map.py).
Save : remember where the stage is right now under that cavity name.

Positions are kept in the file `cavities.yaml` in the folder you start the program from.
"""
import logging
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_map import CavityMap

logger = logging.getLogger(__name__)

CAVITY_FILE = 'cavities.yaml'
MAX_Z_JUMP_UM = 10.0     # Go will not move the piezo z by more than this in one go (safety)


class CavityView():
    '''The widgets (no logic).'''

    def __init__(self, root_frame: tk.Frame):
        self.base_frame = tk.Frame(root_frame)
        self.base_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=4, pady=8)

        tk.Label(self.base_frame, text='Cavities', font='Helvetica 14').grid(
            row=0, column=0, pady=[0, 5], columnspan=3)

        tk.Label(self.base_frame, text='Name', font='Helvetica 10', width=10).grid(row=1, column=0)
        self.name_box = ttk.Combobox(self.base_frame, width=12)      # type a name like 11A02
        self.name_box.grid(row=1, column=1)
        self.go_button = tk.Button(self.base_frame, text='Go', width=8)
        self.go_button.grid(row=1, column=2)

        self.save_button = tk.Button(self.base_frame, text='Save here', width=12)
        self.save_button.grid(row=2, column=1, pady=[4, 0])

        self.status = tk.Label(self.base_frame, text='Type a cavity name, e.g. 11A02',
                               font='Helvetica 10', wraplength=380, justify='left')
        self.status.grid(row=3, column=0, columnspan=3, pady=[6, 0])


class CavityControl():
    '''Connects the widgets to the cavity map and to the existing axis controls.'''

    def __init__(self, parent, gui: CavityView):
        self.parent = parent          # the PositionControllerApplication
        self.gui = gui
        self.map = CavityMap(CAVITY_FILE)
        logger.info(f'Cavity positions are kept in {CAVITY_FILE} (in the folder you started from).')

        self.gui.go_button.config(command=self.go)
        self.gui.save_button.config(command=self.save_here)
        self.gui.name_box.bind('<Return>', self.go)         # Enter in the name box = Go
        self.refresh_names()

    def refresh_names(self):
        self.gui.name_box['values'] = sorted(self.map.points)

    def say(self, text: str):
        self.gui.status.config(text=text)
        logger.info(text)

    # ---------- where the stage is now ----------
    def current_position(self):
        """(x, y, z) as the window shows them (last value sent to each axis)."""
        positioners = self.parent.positioners
        return (positioners['MicroX'].last_write_value,
                positioners['MicroY'].last_write_value,
                positioners['PiezoZ'].last_write_value)

    # ---------- buttons ----------
    def save_here(self):
        name = self.gui.name_box.get()
        try:
            x, y, z = self.current_position()
            self.map.save_point(name, x, y, z)
        except ValueError as error:
            self.say(str(error))
            return
        self.refresh_names()
        self.say(f'Saved {name.strip().upper()}: x={x:.1f}, y={y:.1f}, z={z:.2f}')

    def go(self, tkinter_event=None):
        name = self.gui.name_box.get()
        try:
            x, y, z, kind, message = self.map.lookup(name)
        except ValueError as error:
            self.say(str(error))
            return
        if kind is None:
            self.say(message)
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
        self.say(message + z_note)
        self.parent.root.focus_set()

    @staticmethod
    def set_entry_and_move(axis_control, axis_number: int, value: float):
        entry = getattr(axis_control.gui, f'axis_{axis_number}_set_entry')
        entry.delete(0, 'end')
        entry.insert(0, f'{value:.2f}')
        getattr(axis_control, f'set_axis_{axis_number}')()
