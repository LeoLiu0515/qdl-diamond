"""The cavity part of the window: pick a set, click a cavity to go there.

Click a set      : show the cavities of that set.
Click a cavity   : select it and move the micros (x, y) and the piezo z there.
                   If the position was never saved it is a guess (see cavity_map.py);
                   with nothing to guess from, it only selects.
Save here        : remember where the stage is now as the selected cavity.
Calibrate...     : the guided setup (also shown by itself the first time), inside this window.

Saved positions are kept in cavities.yaml, in the folder you start the program from.
"""
import logging
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.calibration_wizard import CalibrationWizard
from qdlutils.applications.qdlmove.capsule_button import CapsuleButton
from qdlutils.applications.qdlmove.cavity_map import CavityMap, display_name, table_position
from qdlutils.applications.qdlmove.style import TEXT, OK, WARN, ERROR, make_card

logger = logging.getLogger(__name__)

CAVITY_FILE = 'cavities.yaml'
MAX_Z_JUMP_UM = 10.0     # a click will not move the piezo z by more than this at once (safety)


class CavityView():
    '''The widgets (no logic).

    Sets are shown like the table you ticked. Inside a set the letters A, B, C, D are the
    vertical lines (left to right) and the numbers 1, 2, 3 ... count down each line.
    '''

    def __init__(self, root_frame: tk.Frame):
        self.root_frame = root_frame
        self.base_frame = make_card(root_frame, '')
        self.outer = self.base_frame.master            # what is hidden while the setup is shown

        # Where you are now: the cavity you picked, and the stage position
        self.here_title = ttk.Label(self.base_frame, text='', style='Here.TLabel')
        self.here_title.pack(side=tk.TOP, anchor='w')
        self.here_position = ttk.Label(self.base_frame, text='', style='Muted.TLabel')
        self.here_position.pack(side=tk.TOP, anchor='w', pady=[0, 10])

        body = ttk.Frame(self.base_frame, style='Card.TFrame')
        body.pack(side=tk.TOP, anchor='w')
        sets_part = ttk.Frame(body, style='Card.TFrame')
        sets_part.pack(side=tk.LEFT, anchor='n', padx=[0, 24])
        self.set_frame = ttk.Frame(sets_part, style='Card.TFrame')
        self.set_frame.pack(side=tk.TOP, anchor='w')

        cavities_part = ttk.Frame(body, style='Card.TFrame')
        cavities_part.pack(side=tk.LEFT, anchor='n')
        self.set_label = ttk.Label(cavities_part, text='', style='Muted.TLabel')
        self.set_label.pack(side=tk.TOP, anchor='w', pady=[0, 4])
        self.grid_frame = ttk.Frame(cavities_part, style='Card.TFrame')
        self.grid_frame.pack(side=tk.TOP, anchor='w')

        bottom = ttk.Frame(self.base_frame, style='Card.TFrame')
        bottom.pack(side=tk.TOP, fill=tk.X, pady=[12, 0])
        self.save_button = ttk.Button(bottom, text='Save', style='Accent.TButton')
        self.save_button.pack(side=tk.LEFT)
        self.calibrate_button = ttk.Button(bottom, text='Calibrate')
        self.calibrate_button.pack(side=tk.RIGHT)
        self.status = ttk.Label(self.base_frame, text='', style='Status.TLabel', wraplength=300, justify='left')
        self.status.pack(side=tk.TOP, anchor='w', pady=[10, 0])

    def hide(self):
        self.outer.pack_forget()

    def show(self):
        self.outer.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=[0, 12])

    def draw_sets(self, set_names: list, on_click):
        """One button per set, placed like the table you ticked. Returns {set name: button}."""
        for widget in self.set_frame.winfo_children():
            widget.destroy()
        buttons = {}
        for name in set_names:
            row, column = table_position(name)
            button = ttk.Button(self.set_frame, text=name, style='Cell.TButton', width=4,
                                command=lambda name=name: on_click(name))
            button.grid(row=row, column=column, padx=1, pady=1)
            buttons[name] = button
        return buttons

    def draw_cavities(self, rows: list, columns: list, exists, on_click):
        """One button per cavity that exists (exists(row, column) tells).
        `rows` are the letters (drawn left to right), `columns` the numbers (drawn top to bottom).
        Returns {(letter, number): button}."""
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        buttons = {}
        for x, letter in enumerate(rows):
            ttk.Label(self.grid_frame, text=letter, style='Axis.TLabel', anchor='center').grid(row=0, column=x)
        for y, number in enumerate(columns, start=1):
            for x, letter in enumerate(rows):
                if not exists(letter, number):
                    continue                      # no cavity here: leave the cell empty
                button = CapsuleButton(self.grid_frame, str(number),
                                       command=lambda letter=letter, number=number: on_click(letter, number))
                button.grid(row=y, column=x, padx=2, pady=1)
                buttons[(letter, number)] = button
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
        self.refresh_here()
        if not self.map.configured:
            self.calibrate()              # first start: begin with the setup

    # ---------- what is shown ----------
    def redraw(self, set_name: str = None):
        """Draw everything again (also after the sample size was changed)."""
        self.set_name = set_name or self.set_name
        if self.set_name not in self.map.set_names():
            self.set_name = self.map.set_names()[0]
        self.selected = None
        self.set_buttons = self.gui.draw_sets(self.map.set_names(), self.click_set)
        self.gui.set_label.config(text=f'Set {self.set_name}')
        self.cavity_buttons = self.gui.draw_cavities(self.map.row_letters(), self.map.columns(), self.map.exists, self.click)
        self.colour_buttons()

    def colour_buttons(self):
        self.update_here()
        for name, button in self.set_buttons.items():
            if name == self.set_name:
                button.config(style='CellSelected.TButton')
            elif self.map.set_has_saved(name):
                button.config(style='CellSaved.TButton')
            else:
                button.config(style='Cell.TButton')
        for (row, column), button in self.cavity_buttons.items():
            if (row, column) == self.selected:
                button.set_state('selected')
            elif self.map.is_saved(self.set_name, row, column):
                button.set_state('saved')
            else:
                button.set_state('normal')

    def refresh_here(self):
        """Keep the "you are here" lines up to date (also when you move with the pad or the keys)."""
        self.update_here()
        self.gui.base_frame.after(250, self.refresh_here)

    def update_here(self):
        if self.selected is None:
            self.gui.here_title.config(text=f'Set {self.set_name}')
            self.gui.save_button.config(text='Save', state='disabled')
        else:
            name = display_name(self.set_name, *self.selected)
            self.gui.here_title.config(text=name)
            self.gui.save_button.config(text=f'Save as {name}', state='normal')
        try:
            x, y, z = self.current_position()
            self.gui.here_position.config(text=f'x {x:.1f}    y {y:.1f}    z {z:.2f}')
        except (AttributeError, TypeError):
            pass                                  # the axes have not been set yet

    def say(self, text: str, color: str = None):
        """Show a message. Color: OK (green), WARN (amber), ERROR (red)."""
        self.gui.status.config(text=text, foreground=color or TEXT)
        logger.info(text)

    def calibrate(self):
        """The setup replaces the cavity panel inside this window; the stage controls stay."""
        self.gui.hide()
        self.wizard = CalibrationWizard(self.gui.root_frame, self, on_close=self.after_calibrate)

    def after_calibrate(self):
        self.gui.show()
        self.redraw(self.set_name)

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
        message = f'{display_name(set_name, row, column)} saved'
        self.say(message, OK)
        return message

    def save_here(self):
        if self.selected is None:
            self.say('Pick a cavity first.', ERROR)
            return
        self.save_cavity(self.set_name, *self.selected)

    def click_set(self, set_name: str):
        self.redraw(set_name)
        self.say('')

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
                z_note = f'  (z not moved: {jump:.0f} um)'
        self.say(message + z_note, OK if kind == 'saved' and not z_note else WARN)
        self.parent.root.focus_set()

    @staticmethod
    def set_entry_and_move(axis_control, axis_number: int, value: float):
        entry = getattr(axis_control.gui, f'axis_{axis_number}_set_entry')
        entry.delete(0, 'end')
        entry.insert(0, f'{value:.2f}')
        getattr(axis_control, f'set_axis_{axis_number}')()
