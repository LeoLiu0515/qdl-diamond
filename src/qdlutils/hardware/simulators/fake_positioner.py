"""A fake stage/piezo axis for testing the GUI without hardware.

It has the same methods the real positioners have (configure, go_to_position,
step_position, read_position), but only remembers a number.
"""
import logging

logger = logging.getLogger(__name__)


class FakePositioner:

    def __init__(self):
        self.position = 0.0
        self.last_write_value = 0.0     # the real positioners have this; the GUI reads it
        self.min = -1e9
        self.max = 1e9

    def configure(self, config_dict: dict) -> None:
        # Same keys as the real micrometer (min/max) or piezo (min_position/max_position)
        self.min = config_dict.get('min', config_dict.get('min_position', self.min))
        self.max = config_dict.get('max', config_dict.get('max_position', self.max))
        self.position = config_dict.get('start', 0.0)
        self.last_write_value = self.position

    def go_to_position(self, position: float) -> None:
        if not (self.min <= position <= self.max):
            logger.error(f'Position {position} is outside [{self.min}, {self.max}]. Not moving.')
            return
        self.position = position
        self.last_write_value = position

    def step_position(self, dx: float) -> None:
        self.go_to_position(self.position + dx)

    def read_position(self) -> float:
        return self.position
