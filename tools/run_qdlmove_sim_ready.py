"""Open qdlmove with FAKE stages and the setup already done (no need to click through it again).

It uses tools/example_cavities.yaml (the 11/24 set positions; the two cavities inside set 11 are
made-up numbers). Your own cavities.yaml in the folder you start from is used if there is one.
Run:  python tools/run_qdlmove_sim_ready.py
"""
import os
import shutil

from qdlutils.applications.qdlmove.main import PositionControllerApplication

example = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'example_cavities.yaml')
if not os.path.exists('cavities.yaml'):
    shutil.copy(example, 'cavities.yaml')

app = PositionControllerApplication(default_config_filename='qdlmove_sim.yaml', is_root_process=True)
app.run()
