"""The window: a header, the cavity panel, and one panel per group of axes.

Only looks and layout are here. What the buttons DO is in main.py (axes) and
cavity_panel.py (cavities). Colors and fonts are in style.py.
"""
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.cavity_panel import CavityView
from qdlutils.applications.qdlmove.style import APP_TITLE, apply_style


class PositionControllerApplicationView():
    '''
    Main Application GUI which houses the individual controller GUIs.
    '''

    def __init__(self, main_window: tk.Tk):
        apply_style(main_window)

        frame = ttk.Frame(main_window, style='Window.TFrame')
        frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=16, pady=16)

        # Header
        header = ttk.Frame(frame, style='Window.TFrame')
        header.pack(side=tk.TOP, fill=tk.X, pady=[0, 10])
        ttk.Label(header, text='Cavity Navigator', style='Title.TLabel').pack(side=tk.LEFT)
        ttk.Label(header, text='TEST BUILD', style='Badge.TLabel').pack(side=tk.LEFT, padx=10)
        ttk.Label(header, text='Not the standard qdlmove', style='Subtitle.TLabel').pack(side=tk.LEFT)

        # ===============================================================================
        # Edit here to add more controllers
        # ===============================================================================
        # 2. ADD APPLICATION CONTROLLER GUIs HERE
        # This creates a GUI element for the specified axes with the provided names.
        # You must make a controller of the right type and with correct associations
        # in order for the GUI to work properly.
        self.cavity_view = CavityView(root_frame=frame)
        self.micros_view = TwoAxisApplicationView(root_frame=frame,
                                                  title='Micros (um)',
                                                  axis_1_label='X',
                                                  axis_2_label='Y',
                                                  key_hint='Arrow keys: left/right = X, up/down = Y')
        self.piezos_view = ThreeAxisApplicationView(root_frame=frame,
                                                    title='Piezos (um)',
                                                    axis_1_label='X',
                                                    axis_2_label='Y',
                                                    axis_3_label='Z',
                                                    key_hint='Arrow keys: left/right = X, up/down = Y,  + / - = Z')

        # ===============================================================================
        # No edits below here!
        # ===============================================================================


class AxisPanelView():
    '''
    One panel with a row per axis:   name | Now | Set to [Set] | Step

    For axis number n (1, 2, 3 ...) the widgets are called
        axis_n_readout_entry : where the axis is now (read only)
        axis_n_set_entry     : type a position here ...
        axis_n_set_button    : ... and press this (or Enter) to move there
        axis_n_step_entry    : how far one arrow-key press moves
    '''

    def __init__(self, root_frame: tk.Frame, title: str, axis_labels: list, key_hint: str):
        self.base_frame = ttk.LabelFrame(root_frame, text=title, style='Card.TLabelframe', padding=12)
        self.base_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=[0, 10])

        # Column titles
        for column, text in enumerate(['', 'Now', 'Set to', '', 'Step']):
            ttk.Label(self.base_frame, text=text, style='Muted.TLabel').grid(
                row=0, column=column, sticky='w', padx=4)

        for number, label in enumerate(axis_labels, start=1):
            row = number
            ttk.Label(self.base_frame, text=label, style='Axis.TLabel', width=3).grid(
                row=row, column=0, sticky='w', padx=4, pady=3)

            readout = ttk.Entry(self.base_frame, width=10, style='Now.TEntry', justify='right')
            readout.insert(0, 0)
            readout.config(state='readonly')
            readout.grid(row=row, column=1, padx=4, pady=3)

            set_entry = ttk.Entry(self.base_frame, width=10, justify='right')
            set_entry.insert(0, 0)
            set_entry.grid(row=row, column=2, padx=4, pady=3)

            set_button = ttk.Button(self.base_frame, text='Set', width=6)
            set_button.grid(row=row, column=3, padx=4, pady=3)

            step_entry = ttk.Entry(self.base_frame, width=8, justify='right')
            step_entry.insert(0, 0)
            step_entry.grid(row=row, column=4, padx=4, pady=3)

            # The controllers in main.py look the widgets up by these names
            setattr(self, f'axis_{number}_readout_entry', readout)
            setattr(self, f'axis_{number}_set_entry', set_entry)
            setattr(self, f'axis_{number}_set_button', set_button)
            setattr(self, f'axis_{number}_step_entry', step_entry)

        # Arrow-key stepping switch and a reminder of the keys
        last_row = len(axis_labels) + 1
        self.stepping_active = tk.IntVar()
        self.stepping_laser_toggle = ttk.Checkbutton(self.base_frame, variable=self.stepping_active,
                                                     text='Enable stepping with keys')
        self.stepping_laser_toggle.grid(row=last_row, column=0, columnspan=3, sticky='w', padx=4, pady=[8, 0])
        ttk.Label(self.base_frame, text=key_hint, style='Muted.TLabel').grid(
            row=last_row + 1, column=0, columnspan=5, sticky='w', padx=4)


class TwoAxisApplicationView(AxisPanelView):
    '''Application control for two-axis movement (names: axis_1_..., axis_2_...)'''
    def __init__(self, root_frame: tk.Frame, title: str, axis_1_label: str, axis_2_label: str,
                 key_hint: str = ''):
        super().__init__(root_frame, title, [axis_1_label, axis_2_label], key_hint)


class ThreeAxisApplicationView(AxisPanelView):
    '''Application control for three-axis movement (names: axis_1_... to axis_3_...)'''
    def __init__(self, root_frame: tk.Frame, title: str, axis_1_label: str, axis_2_label: str,
                 axis_3_label: str, key_hint: str = ''):
        super().__init__(root_frame, title, [axis_1_label, axis_2_label, axis_3_label], key_hint)
