"""Open qdlmove with FAKE stages and one sample already set up, so you can try it without the setup.

The sample "Practice diamond (11/24)" is made from tools/example_cavities.yaml (the 11/24 set
positions; the two cavities inside set 11 are made-up numbers), in the folder cavity_samples of the
folder you start from. Samples you add yourself are kept there too.
Run:  python tools/run_qdlmove_sim_ready.py
"""
import os

from qdlutils.applications.qdlmove.cavity_map import CavityMap, SampleLibrary
from qdlutils.applications.qdlmove.main import PositionControllerApplication

NAME = 'Practice diamond (11/24)'
library = SampleLibrary()
if library.open(NAME) is None:
    example = CavityMap(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'example_cavities.yaml'))
    example.path, example.name = library.path_for(NAME), NAME
    example.mark_used()

app = PositionControllerApplication(default_config_filename='qdlmove_sim.yaml', is_root_process=True)
app.run()
