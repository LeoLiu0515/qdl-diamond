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
from qdlutils.applications.qdlmove.style import FONTS, TEXT, OK, WARN, ERROR

logger = logging.getLogger(__name__)

CAVITY_FILE = 'cavities.yaml'
MAX_Z_JUMP_UM = 10.0     # Go will not move the piezo z by more than this in one go (safety)


class CavityView():
    '''The widgets (no logic).'''

    def __init__(self, root_frame: tk.Frame):
        self.base_frame = ttk.LabelFrame(root_frame, text='Go to cavity', style='Card.TLabelframe', padding=12)
        self.base_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=[0, 10])

        self.name_box = ttk.Combobox(self.base_frame, width=10, font=FONTS['title'])   # type e.g. 11A02
        self.name_box.grid(row=0, column=0, padx=[0, 8], sticky='w')

        self.go_button = ttk.Button(self.base_frame, text='Go', style='Accent.TButton', width=8)
        self.go_button.grid(row=0, column=1, padx=4)
        self.save_button = ttk.Button(self.base_frame, text='Save here', width=10)
        self.save_button.grid(row=0, column=2, padx=4)

        self.status = ttk.Label(self.base_frame, text='Type a cavity name like 11A02, then press Enter or Go.',
                                style='Status.TLabel', wraplength=420, justify='left')
        self.status.grid(row=1, column=0, columnspan=3, sticky='w', pady=[10, 0])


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

    def say(self, text: str, color: str = None):
        """Show a message under the name box. Color: OK (green), WARN (amber), ERROR (red)."""
        self.gui.status.config(text=text, foreground=color or TEXT)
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
            self.say(str(error), ERROR)
            return
        self.refresh_names()
        self.say(f'Saved {name.strip().upper()}: x={x:.1f}, y={y:.1f}, z={z:.2f}', OK)

    def go(self, tkinter_event=None):
        name = self.gui.name_box.get()
        try:
            x, y, z, kind, message = self.map.lookup(name)
        except ValueError as error:
            self.say(str(error), ERROR)
            return
        if kind is None:
            self.say(message, ERROR)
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
