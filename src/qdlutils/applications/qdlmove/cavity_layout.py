"""Which cavities exist in each set of the sample. Kept in the file layout.yaml.

The file looks like this (you normally edit it from the window, not by hand):

    sets:
      '11':
        A: [1, 2, 3, 4, 5]       # row A has cavities in columns 1-5
        B: [2, 3, 4, 5]          # row B has no cavity in column 1
      '12':
        A: [1, 2, 3]

Every set can have its own shape.
"""
import yaml

# What you get the first time, before you have set anything up: one set, 4 rows x 10 columns
DEFAULT_SETS = {'11': {row: list(range(1, 11)) for row in 'ABCD'}}


def row_letters(count: int):
    return [chr(ord('A') + i) for i in range(count)]


class Layout:

    def __init__(self, path: str):
        self.path = path
        self.sets = {}            # set name -> {row letter: [column numbers]}
        self.load()

    def load(self) -> None:
        try:
            with open(self.path, 'r') as f:
                data = yaml.safe_load(f) or {}
            raw = data.get('sets') or {}
        except FileNotFoundError:
            raw = DEFAULT_SETS
        self.sets = {str(name): {str(row).upper(): sorted(int(c) for c in (cols or []))
                                 for row, cols in rows.items()}
                     for name, rows in raw.items()}
        if not self.sets:
            self.sets = {k: dict(v) for k, v in DEFAULT_SETS.items()}

    def save(self) -> None:
        with open(self.path, 'w') as f:
            yaml.safe_dump({'sets': self.sets}, f, sort_keys=True, default_flow_style=None)

    def set_names(self):
        return sorted(self.sets)

    def rows(self, set_name: str):
        return sorted(self.sets[set_name])

    def n_columns(self, set_name: str) -> int:
        """Width of the grid of this set (the biggest column number used)."""
        columns = [c for cols in self.sets[set_name].values() for c in cols]
        return max(columns) if columns else 1

    def exists(self, set_name: str, row: str, column: int) -> bool:
        return column in self.sets.get(set_name, {}).get(row, [])

    def put_set(self, set_name: str, n_rows: int, present: set) -> None:
        """Create or replace a set. `present` is a set of (row letter, column) that have a cavity."""
        self.sets[set_name] = {row: sorted(c for r, c in present if r == row)
                               for row in row_letters(n_rows)}
        self.save()

    def delete_set(self, set_name: str) -> None:
        self.sets.pop(set_name, None)
        self.save()
