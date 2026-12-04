"""Open qdlmove with fake positioners (no hardware needed). Run: python tools/run_qdlmove_sim.py"""
from qdlutils.applications.qdlmove.main import PositionControllerApplication

app = PositionControllerApplication(default_config_filename='qdlmove_sim.yaml', is_root_process=True)
app.run()
