"""The window: the cavity panel on the left, the stage controls on the right.

Only looks and layout are here. What the buttons DO is in main.py (axes) and
cavity_panel.py (cavities). Colors and fonts are in style.py.

Each stage panel (Micros, Piezos) has:
  - an arrow pad: one click moves the stage by the chosen step,
  - a step size to choose from (1, 10, 100 ...), not to type,
  - a hidden-by-default "Coordinates" part for typing an exact position.
"""
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_panel import CavityView
from qdlutils.applications.qdlmove.style import apply_style, make_card


class PositionControllerApplicationView():
    '''
    Main Application GUI which houses the individual controller GUIs.
    '''

    def __init__(self, main_window: tk.Tk):
        apply_style(main_window)

        frame = ttk.Frame(main_window, style='Window.TFrame')
        frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=16, pady=16)
        left = ttk.Frame(frame, style='Window.TFrame')       # the cavities
        left.pack(side=tk.LEFT, fill=tk.Y, anchor='n', padx=[0, 16])
        right = ttk.Frame(frame, style='Window.TFrame')      # the stage axes
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, anchor='n')

        # ===============================================================================
        # Edit here to add more controllers
        # ===============================================================================
        # 2. ADD APPLICATION CONTROLLER GUIs HERE
        # This creates a GUI element for the specified axes with the provided names.
        # You must make a controller of the right type and with correct associations
        # in order for the GUI to work properly.
        self.cavity_view = CavityView(root_frame=left)
        self.micros_view = TwoAxisApplicationView(root_frame=right, title='Micros', axis_1_label='X',
                                                  axis_2_label='Y', steps=[1, 10, 100, 1000], default_step=10,
                                                  key_hint='Arrow keys')
        self.piezos_view = ThreeAxisApplicationView(root_frame=right, title='Piezos', axis_1_label='X',
                                                    axis_2_label='Y', axis_3_label='Z',
                                                    steps=[0.1, 0.5, 1, 5], default_step=0.5,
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
        super().__init__(parent, style='Now.TLabel', anchor='e', width=10)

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


class SegmentedControl(ttk.Frame):
    '''A row of equal buttons where exactly one is chosen (here: how far one click moves the stage).

    get() gives the chosen number as text, which is what the old "Step" text box gave.
    '''

    def __init__(self, parent: tk.Misc, values: list, default):
        super().__init__(parent, style='Card.TFrame')
        self.value = default
        self.buttons = {}
        for position, value in enumerate(values):
            button = ttk.Button(self, text=f'{value:g}', width=5, command=lambda value=value: self.choose(value))
            button.grid(row=0, column=position)
            self.buttons[value] = button
        self.choose(default)

    def choose(self, value):
        self.value = value
        for other, button in self.buttons.items():
            button.config(style='SegOn.TButton' if other == value else 'Seg.TButton')

    def get(self):
        return str(self.value)

    def insert(self, index, value):           # same call a text box has
        self.choose(float(value) if float(value) in self.buttons else self.value)

    def delete(self, first, last=None):
        pass


class AxisPanelView():
    '''
    One panel for a group of axes.

    For axis number n (1, 2, 3 ...) the widgets are called
        axis_n_readout_entry : where the axis is now (plain text, not a box)
        axis_n_set_entry     : type a position here ...
        axis_n_set_button    : ... and press this (or Enter) to move there
        axis_n_step_entry    : the step choice (shared by the whole panel)
    and `pad` holds the arrow buttons: left, right, up, down (and z_up, z_down for 3 axes).
    '''

    def __init__(self, root_frame: tk.Frame, title: str, axis_labels: list, steps: list,
                 default_step, key_hint: str):
        self.base_frame = make_card(root_frame, title)
        self.pad = {}

        # Top: the arrow pad and, next to it, the step size
        top = ttk.Frame(self.base_frame, style='Card.TFrame')
        top.pack(side=tk.TOP, fill=tk.X)
        pad_frame = ttk.Frame(top, style='Card.TFrame')
        pad_frame.pack(side=tk.LEFT)
        for name, text, row, column in [('up', '▲', 0, 1), ('left', '◀', 1, 0),
                                        ('right', '▶', 1, 2), ('down', '▼', 2, 1)]:
            button = ttk.Button(pad_frame, text=text, style='Pad.TButton', width=3)
            button.grid(row=row, column=column, padx=1, pady=1)
            self.pad[name] = button
        if len(axis_labels) == 3:                                   # a third axis: up and down for Z
            ttk.Label(pad_frame, text=axis_labels[2], style='Axis.TLabel', anchor='center').grid(row=0, column=4)
            for name, text, row in [('z_up', '▲', 1), ('z_down', '▼', 2)]:
                button = ttk.Button(pad_frame, text=text, style='Pad.TButton', width=3)
                button.grid(row=row, column=4, padx=1, pady=1)
                self.pad[name] = button
            ttk.Frame(pad_frame, style='Card.TFrame', width=14).grid(row=0, column=3)

        step_frame = ttk.Frame(top, style='Card.TFrame')
        step_frame.pack(side=tk.LEFT, anchor='n', padx=[22, 0])
        ttk.Label(step_frame, text='Step (µm)', style='Muted.TLabel').pack(side=tk.TOP, anchor='w', pady=[0, 4])
        self.step_choice = SegmentedControl(step_frame, steps, default_step)
        self.step_choice.pack(side=tk.TOP, anchor='w')

        # Arrow keys on / off
        self.stepping_active = tk.IntVar()
        self.stepping_laser_toggle = ttk.Checkbutton(self.base_frame, variable=self.stepping_active, text=key_hint)
        self.stepping_laser_toggle.pack(side=tk.TOP, anchor='w', pady=[10, 0])

        # "Coordinates": typing an exact position. Hidden until you open it.
        self.coordinates_open = False
        self.link = ttk.Button(self.base_frame, text='▸  Coordinates', style='Link.TButton',
                               command=self.toggle_coordinates)
        self.link.pack(side=tk.TOP, anchor='w', pady=[6, 0])
        self.coordinates = ttk.Frame(self.base_frame, style='Card.TFrame')
        for column, text in enumerate(['', 'Now', 'Go to', '']):
            ttk.Label(self.coordinates, text=text, style='Muted.TLabel').grid(row=0, column=column, sticky='w', padx=4)
        for number, label in enumerate(axis_labels, start=1):
            ttk.Label(self.coordinates, text=label, style='Axis.TLabel', width=3).grid(
                row=number, column=0, sticky='w', padx=4, pady=3)
            readout = ReadoutLabel(self.coordinates)
            readout.insert(0, 0)
            readout.grid(row=number, column=1, padx=4, pady=3)
            set_entry = ttk.Entry(self.coordinates, width=10, justify='right')
            set_entry.insert(0, 0)
            set_entry.grid(row=number, column=2, padx=4, pady=3)
            set_button = ttk.Button(self.coordinates, text='Set', width=6)
            set_button.grid(row=number, column=3, padx=4, pady=3)

            # The controllers in main.py look the widgets up by these names
            setattr(self, f'axis_{number}_readout_entry', readout)
            setattr(self, f'axis_{number}_set_entry', set_entry)
            setattr(self, f'axis_{number}_set_button', set_button)
            setattr(self, f'axis_{number}_step_entry', self.step_choice)

    def toggle_coordinates(self):
        self.coordinates_open = not self.coordinates_open
        if self.coordinates_open:
            self.link.config(text='▾  Coordinates')
            self.coordinates.pack(side=tk.TOP, anchor='w', pady=[4, 0])
        else:
            self.link.config(text='▸  Coordinates')
            self.coordinates.pack_forget()


class TwoAxisApplicationView(AxisPanelView):
    '''Application control for two-axis movement (names: axis_1_..., axis_2_...)'''
    def __init__(self, root_frame: tk.Frame, title: str, axis_1_label: str, axis_2_label: str,
                 steps: list, default_step, key_hint: str = ''):
        super().__init__(root_frame, title, [axis_1_label, axis_2_label], steps, default_step, key_hint)


class ThreeAxisApplicationView(AxisPanelView):
    '''Application control for three-axis movement (names: axis_1_... to axis_3_...)'''
    def __init__(self, root_frame: tk.Frame, title: str, axis_1_label: str, axis_2_label: str,
                 axis_3_label: str, steps: list, default_step, key_hint: str = ''):
        super().__init__(root_frame, title, [axis_1_label, axis_2_label, axis_3_label], steps,
                         default_step, key_hint)
