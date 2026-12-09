"""The window: a header, the cavity panel, and one panel per group of axes.

Only looks and layout are here. What the buttons DO is in main.py (axes) and
cavity_panel.py (cavities). Colors and fonts are in style.py.
"""
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_panel import CavityView
from qdlutils.applications.qdlmove.step_picker import StepPicker
from qdlutils.applications.qdlmove.style import apply_style, make_card
from qdlutils.applications.qdlmove.switch import Switch


MICRO_STEPS = (10, 50, 100)     # the three quick choices for how far one arrow-key press moves the micros (um)
PIEZO_STEPS = (0.1, 0.5, 1)     # ... and the piezos (um); the first one is the starting value
MICRO_STEP_DEFAULT = 50
PANEL_WIDTH = 250             # the middle column (the picked cavity, or the setup)


class PositionControllerApplicationView():
    '''
    Main Application GUI which houses the individual controller GUIs.
    '''

    def __init__(self, main_window: tk.Tk):
        apply_style(main_window)

        frame = ttk.Frame(main_window, style='Window.TFrame')
        frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=24, pady=20)
        # Three columns of fixed size, so the window never changes shape:
        #   the map (where everything is; click to go) | the picked cavity or the setup | the stage
        self.map_frame = ttk.Frame(frame, style='Window.TFrame')
        self.map_frame.pack(side=tk.LEFT, anchor='n')
        middle = ttk.Frame(frame, style='Window.TFrame', width=PANEL_WIDTH, height=1)
        middle.pack(side=tk.LEFT, fill=tk.Y, padx=[28, 40])
        middle.pack_propagate(False)                         # keep its width whatever page is shown
        right = ttk.Frame(frame, style='Window.TFrame')
        right.pack(side=tk.LEFT, fill=tk.Y, anchor='n')

        # ===============================================================================
        # Edit here to add more controllers
        # ===============================================================================
        # 2. ADD APPLICATION CONTROLLER GUIs HERE
        # This creates a GUI element for the specified axes with the provided names.
        # You must make a controller of the right type and with correct associations
        # in order for the GUI to work properly.
        self.cavity_view = CavityView(root_frame=middle)
        self.micros_view = TwoAxisApplicationView(root_frame=right,
                                                  title='Micros',
                                                  axis_1_label='X',
                                                  axis_2_label='Y',
                                                  key_hint='Arrow keys')
        self.piezos_view = ThreeAxisApplicationView(root_frame=right,
                                                    title='Piezos',
                                                    axis_1_label='X',
                                                    axis_2_label='Y',
                                                    axis_3_label='Z',
                                                    key_hint='Arrow keys, + −')

        # ===============================================================================
        # No edits below here!
        # ===============================================================================


class ReadoutLabel(ttk.Label):
    '''Plain text that shows where an axis is now. It cannot be clicked or typed into.

    It answers the same calls as a text box (insert, delete, get, config(state=...)), so the
    controllers in main.py can fill it the way they always did.
    '''

    def __init__(self, parent: tk.Misc):
        super().__init__(parent, style='Now.TLabel', anchor='e', width=8)

    def delete(self, first, last=None):
        super().configure(text='')

    def insert(self, index, value):
        super().configure(text=str(value))

    def get(self):
        return self.cget('text')

    def configure(self, cnf=None, **kw):
        kw.pop('state', None)                 # a label has no read-only / normal state
        if cnf or kw:
            return super().configure(cnf, **kw)

    config = configure


class AxisPanelView():
    '''
    One group of axes, one row per axis:   name | Now | Go to [Set] | Step

    The heading row is also the column heading: "Micros   Now   Go to   Step".

    For axis number n (1, 2, 3 ...) the widgets are called
        axis_n_readout_entry : where the axis is now (plain text, not a box)
        axis_n_set_entry     : type a position here ...
        axis_n_set_button    : ... and press this (or Enter) to move there
        axis_n_step_entry    : how far one arrow-key press moves
    '''

    def __init__(self, root_frame: tk.Frame, title: str, axis_labels: list, key_hint: str,
                 step_choices: tuple = MICRO_STEPS, step_default: float = MICRO_STEP_DEFAULT):
        self.base_frame = make_card(root_frame, '', expand=False)
        self.step_entries = []

        ttk.Label(self.base_frame, text=title, style='Section.TLabel').grid(
            row=0, column=0, columnspan=2, sticky='w', pady=[0, 8])
        # Three quick choices for the Step of all axes of this group (right above the Step column)
        self.step_picker = StepPicker(self.base_frame, list(step_choices), self.set_all_steps)
        self.step_picker.grid(row=0, column=2, columnspan=3, sticky='e', padx=[0, 6], pady=[0, 8])
        # Each heading sits right above the right edge of the numbers under it (numbers are right-aligned)
        for column, text, padx in ((1, 'Now', [0, 20]), (2, 'Go to', [6, 10]), (4, 'Step', [6, 10])):
            ttk.Label(self.base_frame, text=text, style='Muted.TLabel').grid(
                row=1, column=column, sticky='e', padx=padx, pady=[0, 2])

        for number, label in enumerate(axis_labels, start=2):
            ttk.Label(self.base_frame, text=label, style='Axis.TLabel').grid(
                row=number, column=0, sticky='w', padx=[0, 8], pady=4)

            readout = ReadoutLabel(self.base_frame)
            readout.insert(0, 0)
            readout.grid(row=number, column=1, padx=[0, 20], pady=3)

            set_entry = ttk.Entry(self.base_frame, width=10, justify='right')
            set_entry.insert(0, 0)
            set_entry.grid(row=number, column=2, padx=6, pady=3)

            set_button = ttk.Button(self.base_frame, text='Set', style='Quiet.TButton', width=4)
            set_button.grid(row=number, column=3, padx=[0, 6], pady=3)

            step_entry = ttk.Entry(self.base_frame, width=6, justify='right')
            step_entry.insert(0, StepPicker.label(step_default))
            step_entry.grid(row=number, column=4, padx=6, pady=3)
            step_entry.bind('<KeyRelease>', lambda event: self.light_step_choice(), add='+')
            self.step_entries.append(step_entry)

            # The controllers in main.py look the widgets up by these names
            axis = number - 1                      # axis 1, 2, 3 (the rows start at 2)
            setattr(self, f'axis_{axis}_readout_entry', readout)
            setattr(self, f'axis_{axis}_set_entry', set_entry)
            setattr(self, f'axis_{axis}_set_button', set_button)
            setattr(self, f'axis_{axis}_step_entry', step_entry)

        # Arrow-key stepping switch (an on/off switch; main.py uses it like a tick box)
        self.stepping_active = tk.IntVar()
        self.stepping_laser_toggle = Switch(self.base_frame, variable=self.stepping_active,
                                            text=key_hint or 'Arrow keys')
        self.stepping_laser_toggle.grid(row=len(axis_labels) + 2, column=0, columnspan=5, sticky='w', pady=[12, 0])
        self.light_step_choice()

    def set_all_steps(self, value):
        """A quick choice was clicked: every axis of this group gets that Step."""
        for entry in self.step_entries:
            entry.delete(0, 'end')
            entry.insert(0, StepPicker.label(value))
        self.light_step_choice()
        self.base_frame.winfo_toplevel().focus_set()          # so the arrow keys move the stage, not a text cursor

    def light_step_choice(self):
        """Light the quick choice that equals the Step of all axes (none if they differ or are not a choice)."""
        try:
            values = {float(entry.get()) for entry in self.step_entries}
        except ValueError:
            values = set()
        self.step_picker.select_value(values.pop() if len(values) == 1 else None)


class TwoAxisApplicationView(AxisPanelView):
    '''Application control for two-axis movement (names: axis_1_..., axis_2_...)'''
    def __init__(self, root_frame: tk.Frame, title: str, axis_1_label: str, axis_2_label: str,
                 key_hint: str = ''):
        super().__init__(root_frame, title, [axis_1_label, axis_2_label], key_hint, MICRO_STEPS, MICRO_STEP_DEFAULT)


class ThreeAxisApplicationView(AxisPanelView):
    '''Application control for three-axis movement (names: axis_1_... to axis_3_...)'''
    def __init__(self, root_frame: tk.Frame, title: str, axis_1_label: str, axis_2_label: str,
                 axis_3_label: str, key_hint: str = ''):
        super().__init__(root_frame, title, [axis_1_label, axis_2_label, axis_3_label], key_hint,
                         PIEZO_STEPS, PIEZO_STEPS[0])
