"""A small window for describing one set of the sample: how many rows and columns,
and which cavities really exist (tick = there is a cavity)."""
import tkinter as tk
from tkinter import ttk, messagebox

from qdlutils.applications.qdlmove.cavity_layout import Layout, row_letters
from qdlutils.applications.qdlmove.style import BG, make_card


class LayoutEditor(tk.Toplevel):

    def __init__(self, parent: tk.Misc, layout: Layout, set_name: str, on_done):
        super().__init__(parent)
        self.title('Edit layout')
        self.configure(bg=BG)
        self.layout = layout
        self.on_done = on_done            # called with the set name after Save / Delete
        self.ticks = {}                   # (row letter, column) -> tk.IntVar (1 = cavity exists)

        card = make_card(self, 'One set')
        card.master.pack_configure(padx=16, pady=[16, 0])

        # Name of the set: pick an existing one to change it, or type a new name to make a copy
        ttk.Label(card, text='Set name').grid(row=0, column=0, sticky='w')
        self.name_box = ttk.Combobox(card, width=8, values=layout.set_names())
        self.name_box.grid(row=0, column=1, sticky='w', padx=6)
        self.name_box.set(set_name)
        self.name_box.bind('<<ComboboxSelected>>', self.load_set)

        ttk.Label(card, text='Rows').grid(row=1, column=0, sticky='w', pady=[8, 0])
        self.rows_box = ttk.Spinbox(card, from_=1, to=8, width=4, command=self.rebuild)
        self.rows_box.grid(row=1, column=1, sticky='w', padx=6, pady=[8, 0])
        ttk.Label(card, text='Columns').grid(row=2, column=0, sticky='w', pady=[4, 0])
        self.columns_box = ttk.Spinbox(card, from_=1, to=24, width=4, command=self.rebuild)
        self.columns_box.grid(row=2, column=1, sticky='w', padx=6, pady=[4, 0])
        for box in (self.rows_box, self.columns_box):
            box.bind('<Return>', self.rebuild)
            box.bind('<FocusOut>', self.rebuild)

        ttk.Label(card, text='Tick the cavities that exist:', style='Muted.TLabel').grid(
            row=3, column=0, columnspan=3, sticky='w', pady=[12, 4])
        self.grid_frame = ttk.Frame(card, style='Card.TFrame')
        self.grid_frame.grid(row=4, column=0, columnspan=3, sticky='w')

        buttons = ttk.Frame(self, style='Window.TFrame')
        buttons.pack(side=tk.TOP, fill=tk.X, padx=16, pady=12)
        ttk.Button(buttons, text='Save', style='Accent.TButton', command=self.save).pack(side=tk.LEFT)
        ttk.Button(buttons, text='Delete this set', command=self.delete).pack(side=tk.LEFT, padx=8)
        ttk.Button(buttons, text='Cancel', command=self.destroy).pack(side=tk.RIGHT)

        self.load_set()

    # ---------- showing the tick boxes ----------
    def load_set(self, tkinter_event=None):
        """Fill the window from the stored layout of the set named in the box (if it exists)."""
        name = self.name_box.get().strip()
        self.ticks = {}
        if name in self.layout.sets:
            self.rows_box.set(len(self.layout.rows(name)))
            self.columns_box.set(self.layout.n_columns(name))
            for row in self.layout.rows(name):
                for column in range(1, self.layout.n_columns(name) + 1):
                    self.ticks[(row, column)] = tk.IntVar(value=int(self.layout.exists(name, row, column)))
        elif not self.rows_box.get():
            self.rows_box.set(4)
            self.columns_box.set(10)
        self.rebuild()

    def size(self):
        try:
            return max(1, min(8, int(self.rows_box.get()))), max(1, min(24, int(self.columns_box.get())))
        except ValueError:
            return 1, 1

    def rebuild(self, tkinter_event=None):
        """Draw the tick boxes for the current number of rows and columns (keeps old ticks)."""
        n_rows, n_columns = self.size()
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        for column in range(1, n_columns + 1):
            ttk.Label(self.grid_frame, text=str(column), style='Muted.TLabel').grid(row=0, column=column)
        for r, row in enumerate(row_letters(n_rows), start=1):
            ttk.Label(self.grid_frame, text=row, style='Axis.TLabel').grid(row=r, column=0, padx=[0, 6])
            for column in range(1, n_columns + 1):
                if (row, column) not in self.ticks:
                    self.ticks[(row, column)] = tk.IntVar(value=1)       # new cells start ticked
                ttk.Checkbutton(self.grid_frame, variable=self.ticks[(row, column)]).grid(row=r, column=column)

    # ---------- buttons ----------
    def save(self):
        name = self.name_box.get().strip()
        if not name:
            messagebox.showerror('Edit layout', 'Please type a name for the set (for example 11).', parent=self)
            return
        n_rows, n_columns = self.size()
        present = {(row, column) for (row, column), var in self.ticks.items()
                   if var.get() and row in row_letters(n_rows) and column <= n_columns}
        self.layout.put_set(name, n_rows, present)
        self.on_done(name)
        self.destroy()

    def delete(self):
        name = self.name_box.get().strip()
        if name not in self.layout.sets:
            return
        if len(self.layout.sets) == 1:
            messagebox.showinfo('Edit layout', 'This is the only set, so it cannot be deleted.', parent=self)
            return
        if messagebox.askyesno('Edit layout', f'Delete the layout of set {name}?\n'
                               '(Saved positions are kept in cavities.yaml.)', parent=self):
            self.layout.delete_set(name)
            self.on_done(self.layout.set_names()[0])
            self.destroy()
