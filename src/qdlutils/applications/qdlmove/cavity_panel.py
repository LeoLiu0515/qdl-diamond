"""The cavity part of the window: the cavity you picked, and Save here.

Click a cavity on the map : pick it and move the micros (x, y) and the piezo z there.
                            If its position was never saved it is a guess (see cavity_map.py);
                            with nothing to guess from, it is only picked.
Save here                 : remember where the stage is now as the picked cavity.
File > Choose Sample      : the start screen: pick your sample from the saved ones (Cmd-O / Ctrl-O).
File > New Sample         : name a new sample and set it up (Cmd-N / Ctrl-N).
                            The start screen is also shown every time the program starts.

Every sample is kept in its own file in the folder cavity_samples (in the folder you start from).
"""
import logging
import tkinter as tk
from tkinter import ttk

from qdlutils.applications.qdlmove.calibration_wizard import CalibrationWizard
from qdlutils.applications.qdlmove.cavity_map import CavityMap, SampleLibrary, display_name
from qdlutils.applications.qdlmove.simulation import simulated_position
from qdlutils.hardware.simulators.fake_positioner import FakePositioner
from qdlutils.applications.qdlmove.style import ERROR, MAP_SAVED, MUTED, TEXT, make_card

logger = logging.getLogger(__name__)

MAX_Z_JUMP_UM = 10.0     # a click will not move the piezo z by more than this at once (safety)
# Where the beam is = the micros + the piezos (all in um). +1: a positive piezo x (or y) moves the beam the same
# way as a positive micro x (or y); the piezo config (invert_axis) is set so. Use -1 here if one is the other way.
PIEZO_SIGN = (1.0, 1.0)
PANEL_TEXT_WIDTH = 240   # long messages wrap at this width (pixels)


class CavityView():
    '''The widgets (no logic): the picked cavity's name, what we know about it, Save here.'''

    def __init__(self, root_frame: tk.Frame):
        self.root_frame = root_frame
        self.base_frame = make_card(root_frame, '')
        self.outer = self.base_frame.master            # what is hidden while the setup is shown

        self.sample = ttk.Label(self.base_frame, text='', style='Muted.TLabel')       # whose sample
        self.sample.pack(side=tk.TOP, anchor='w')
        self.name = ttk.Label(self.base_frame, text='', style='Hero.TLabel')
        self.name.pack(side=tk.TOP, anchor='w')
        self.state = ttk.Label(self.base_frame, text='', style='Status.TLabel', wraplength=PANEL_TEXT_WIDTH,
                               justify='left')
        self.state.pack(side=tk.TOP, anchor='w', pady=[2, 0])
        self.save_button = ttk.Button(self.base_frame, text='Save here', style='Accent.TButton')
        self.save_button.pack(side=tk.TOP, fill=tk.X, pady=[22, 0], ipady=3)
        self.status = ttk.Label(self.base_frame, text='', style='Status.TLabel', wraplength=PANEL_TEXT_WIDTH,
                                justify='left')
        self.status.pack(side=tk.TOP, anchor='w', pady=[10, 0])


    def hide(self):
        self.outer.pack_forget()

    def show(self):
        self.outer.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=[0, 28])


class CavityControl():
    '''Connects the panel and the map to the cavity positions and to the existing axis controls.'''

    def __init__(self, parent, gui: CavityView):
        self.parent = parent          # the PositionControllerApplication
        self.gui = gui
        self.library = SampleLibrary()
        self.map = self.library.last() or CavityMap()      # the sample used last; replaced on the start screen
        self.selected = None          # (set, row, column) of the picked cavity
        self.wizard = None            # the setup, while it is shown
        self.last_message = ''        # what the last save said
        self.sample_map = None        # the map, made by main.py right after this
        logger.info(f'Samples are kept in the folder {self.library.folder} (in the folder you start from).')

        self.gui.save_button.config(command=self.save_here)
        self.add_menu()
        self.show_selected()
        self.calibrate()                  # every start begins with the setup: same sample, new sample, or not moved

    # ---------- what is shown ----------
    def show_selected(self):
        """The big name, one line on what we know about it, and the ring on the map."""
        self.gui.sample.config(text=self.map.name)
        key = self.selected
        if key is None:
            self.gui.name.config(text='No cavity', foreground=MUTED)
            self.gui.state.config(text='', foreground=MUTED)
            self.gui.save_button.state(['disabled'])
        else:
            self.gui.name.config(text=display_name(*key), foreground=TEXT)
            if self.map.is_saved(*key):
                self.gui.state.config(text='Saved', foreground=MAP_SAVED)
            elif self.map.lookup(*key)[3] is None:
                self.gui.state.config(text='No position yet', foreground=ERROR)    # nothing to go to (see the red line)
            else:
                self.gui.state.config(text='Estimated', foreground=MUTED)
            self.gui.save_button.state(['!disabled'])
        if self.sample_map is not None:
            self.sample_map.set_focus(key)

    def redraw(self, set_name: str = None):
        """Draw everything again (also after the sample size was changed)."""
        if self.selected is not None and (self.selected[0] not in self.map.set_names()
                                          or not self.map.exists(*self.selected[1:])):
            self.selected = None                   # that cavity is not on this sample any more
        self.redraw_map()
        self.show_selected()

    def redraw_map(self):
        if self.sample_map is not None:
            self.sample_map.redraw()

    def say(self, text: str, color: str = None):
        """A short message under Save here (errors and warnings)."""
        self.gui.status.config(text=text, foreground=color or MUTED)
        if text:
            logger.info(text)

    def add_menu(self):
        """File > Choose Sample... and New Sample..., in the menu bar (at the top of the screen on a Mac,
        of the window on Windows)."""
        root = self.parent.root
        mac = root.tk.call('tk', 'windowingsystem') == 'aqua'
        key = 'Command' if mac else 'Ctrl+'
        menubar = tk.Menu(root)
        file_menu = tk.Menu(menubar, tearoff=False)
        file_menu.add_command(label='Choose Sample\u2026', command=self.calibrate,
                              accelerator=f'{key}-O' if mac else 'Ctrl+O')
        file_menu.add_command(label='New Sample\u2026', command=lambda: self.calibrate(new=True),
                              accelerator=f'{key}-N' if mac else 'Ctrl+N')
        menubar.add_cascade(label='File', menu=file_menu)
        root.config(menu=menubar)
        root.bind('<Command-o>' if mac else '<Control-o>', lambda event: self.calibrate())
        root.bind('<Command-n>' if mac else '<Control-n>', lambda event: self.calibrate(new=True))

    # ---------- the sample on the stage ----------
    def open_sample(self, name: str) -> bool:
        """Make this saved sample the one on the stage."""
        sample = self.library.open(name)
        if sample is None:
            return False
        self.use_sample(sample)
        return True

    def new_sample(self, name: str) -> str:
        """Make a new sample with this name. Returns '' or what is wrong with the name."""
        if not name.strip():
            return 'Give the sample a name.'
        sample = self.library.create(name)
        if sample is None:
            return f'There is already a sample called "{name.strip()}". Choose it on the start screen, or use another name.'
        self.use_sample(sample)
        return ''

    def use_sample(self, sample):
        self.map = sample
        self.map.mark_used()
        self.selected = None
        self.redraw()

    def calibrate(self, new: bool = False):
        """The setup: the start screen (choose a sample), or with new=True straight to naming a new
        sample. It replaces this panel inside the window; the stage controls stay."""
        if self.wizard is not None:
            if new:
                self.wizard.choose_new()
            return                                   # already open
        self.gui.hide()
        self.wizard = CalibrationWizard(self.gui.root_frame, self, on_close=self.after_calibrate, new=new)
        self.redraw_map()                            # the start page hides the map

    def after_calibrate(self):
        self.wizard = None
        self.gui.show()
        self.say('')
        self.redraw()

    # ---------- the map ----------
    def map_shown(self) -> bool:
        """Not on the setup's first pages: until you say which sample is on the stage (and, for a new
        sample, which sets it has), the map would show places that are not known."""
        return self.wizard is None or self.wizard.page not in ('start', 'name', 'table')

    def map_is_schematic(self) -> bool:
        """True while the reference cavities are being found: the map is then only a picture."""
        return self.wizard is not None and self.wizard.page == 'steps'

    def map_can_pick(self, key) -> bool:
        if self.wizard is not None:
            return self.wizard.can_pick(key)       # during the setup: only cavities of the set to find
        return True

    def map_click(self, key):
        if self.wizard is not None:
            self.wizard.pick(key)
        else:
            self.go_to_cavity(*key)

    # ---------- the test version (fake stages) ----------
    def is_test_version(self) -> bool:
        """True when every axis is a fake one (no hardware): then the setup offers made-up measurements."""
        axes = ('MicroX', 'MicroY', 'PiezoX', 'PiezoY', 'PiezoZ')
        return all(isinstance(self.parent.positioners[name], FakePositioner) for name in axes)

    def use_test_data(self, key):
        """Test version only: put the (fake) stage where a made-up sample has this cavity, as if you had
        centred on its signal. The micros take it to the nearest 10 um and the piezos the rest, so both
        are used, like a real fine-tuning."""
        x, y, z = simulated_position(self.map, key)
        micro_x, micro_y = round(x, -1), round(y, -1)
        for axis, value in ((1, micro_x), (2, micro_y)):
            self.set_entry_and_move(self.parent.micros_application, axis, value)
        for axis, value in ((1, x - micro_x), (2, y - micro_y), (3, z)):
            self.set_entry_and_move(self.parent.piezos_application, axis, value)

    # ---------- where the stage is now ----------
    def axis_value(self, name: str) -> float:
        """The last value sent to an axis (the window shows the same); 0 if nothing was sent yet."""
        value = self.parent.positioners[name].last_write_value
        return 0.0 if value is None else float(value)

    def stage_state(self):
        """(micro x, micro y, piezo x, piezo y, piezo z): everything the stage is made up of now."""
        return (self.axis_value('MicroX'), self.axis_value('MicroY'),
                self.axis_value('PiezoX'), self.axis_value('PiezoY'), self.axis_value('PiezoZ'))

    def current_position(self):
        """(x, y, z) of the beam as the window shows them: x and y are the micros AND the piezos together
        (a cavity found with the piezo is not where the micros alone say), z is the piezo z."""
        micro_x, micro_y, piezo_x, piezo_y, piezo_z = self.stage_state()
        return (micro_x + PIEZO_SIGN[0] * piezo_x, micro_y + PIEZO_SIGN[1] * piezo_y, piezo_z)

    # ---------- go and save ----------
    def go_to_cavity(self, set_name: str, row: str, column: int):
        """Pick this cavity and move there (if its position is saved or can be worked out)."""
        self.selected = (set_name, row, column)
        self.show_selected()
        x, y, z, kind, message = self.map.lookup(set_name, row, column)
        if kind is None:
            self.say(message, ERROR)               # nothing to go to; only picked
            return
        self.say(self.move_to((set_name, row, column), x, y, z, kind), ERROR)
        self.parent.root.focus_set()

    def save_cavity(self, set_name: str, row: str, column: int) -> bool:
        """Save the position the stage is at now as this cavity. Returns False (and saves nothing)
        if the stage is exactly where another saved cavity is: it was not moved. The message is in
        `self.last_message`."""
        x, y, z = self.current_position()
        micro_x, micro_y, piezo_x, piezo_y, _ = self.stage_state()
        other = self.map.same_place_as(set_name, row, column, x, y)
        if other is not None:
            self.last_message = f'Same position as {other}: move the stage first.'
            self.say(self.last_message, ERROR)
            return False
        self.map.save_point(set_name, row, column, x, y, z, micro=(micro_x, micro_y), piezo=(piezo_x, piezo_y))
        self.redraw_map()
        self.show_selected()
        problem = self.map.fit_problem()
        self.last_message = problem or f'{display_name(set_name, row, column)} saved'
        self.say(problem or '', ERROR)             # a position that is probably in the wrong place
        logger.info(self.last_message)
        return True

    def save_here(self):
        if self.selected is None:
            self.say('Click a cavity on the map first.', ERROR)
            return
        self.save_cavity(*self.selected)

    def in_range(self, positioner_name: str, value: float) -> bool:
        """Would this axis accept this position? (Checked before anything moves, so a position that is
        out of range cannot leave the stage half way: X moved but Y refused.)"""
        positioner = self.parent.positioners[positioner_name]
        if hasattr(positioner, 'is_valid_position'):                  # the micrometers
            return bool(positioner.is_valid_position(value))
        if hasattr(positioner, 'min') and hasattr(positioner, 'max'):                  # the fake axes of the test version
            return bool(positioner.min <= value <= positioner.max)
        if hasattr(positioner, 'validate_value') and hasattr(positioner, '_microns_to_volts'):   # the piezos
            try:
                positioner.validate_value(positioner._microns_to_volts(value))
            except ValueError:
                return False
        return True

    def move_to(self, key, x: float, y: float, z: float, kind: str) -> str:
        """Go to a cavity. A saved one: the stage is put back exactly as it was when it was saved (micros and
        piezos). One that is only worked out (guessed): the micros go to x, y and the piezos x, y to 0, so the
        piezos have all their range for the fine-tuning. Returns a short note if something was not moved."""
        state = self.map.saved_state(*key) if kind == 'saved' else None
        if state is not None:
            return self.move_to_state(*state)
        return self.move_stage(x, y, z)

    def move_stage(self, x: float, y: float, z: float = None) -> str:
        """The beam to (x, y): micros to (x, y) and piezo x, y to 0; piezo z to z. Everything goes through the
        normal Go to boxes, so the window readouts update as usual. z is only moved if it is a small step
        (safety). Returns a short note if something was not moved ('' if all went)."""
        return self.move_to_state(x, y, 0.0, 0.0, z)

    def move_to_state(self, micro_x: float, micro_y: float, piezo_x: float, piezo_y: float, z: float = None) -> str:
        """Put the micros and the piezos at these values (everything is checked before anything moves, so
        an axis that refuses cannot leave the stage half way)."""
        for name, value in (('MicroX', micro_x), ('MicroY', micro_y)):
            if not self.in_range(name, value):
                return f'Not moved: {name} {value:.0f} is outside the range of the micros.'
        for name, value in (('PiezoX', piezo_x), ('PiezoY', piezo_y)):
            if not self.in_range(name, value):
                return f'Not moved: {name} {value:.1f} is outside the piezo range.'
        move_z = z is not None
        if move_z and not self.in_range('PiezoZ', z):
            return f'z {z:.1f} is outside the piezo range: z not moved.'
        self.set_entry_and_move(self.parent.micros_application, 1, micro_x)
        self.set_entry_and_move(self.parent.micros_application, 2, micro_y)
        self.set_entry_and_move(self.parent.piezos_application, 1, piezo_x)
        self.set_entry_and_move(self.parent.piezos_application, 2, piezo_y)
        if not move_z:
            return ''
        jump = abs(z - self.axis_value('PiezoZ'))
        if jump > MAX_Z_JUMP_UM:
            return f'z not moved (it would jump {jump:.1f} µm, limit {MAX_Z_JUMP_UM:.0f}).'
        self.set_entry_and_move(self.parent.piezos_application, 3, z)
        return ''

    def go_to_saved(self, set_name: str, row: str, column: int) -> bool:
        """Move to a cavity that was saved. Returns False if it was not saved (then nothing moves)."""
        if not self.map.is_saved(set_name, row, column):
            return False
        x, y, z, kind, _ = self.map.lookup(set_name, row, column)
        self.move_to((set_name, row, column), x, y, z, kind)
        return True

    @staticmethod
    def set_entry_and_move(axis_control, axis_number: int, value: float):
        entry = getattr(axis_control.gui, f'axis_{axis_number}_set_entry')
        entry.delete(0, 'end')
        entry.insert(0, f'{value:.2f}')
        getattr(axis_control, f'set_axis_{axis_number}')()
