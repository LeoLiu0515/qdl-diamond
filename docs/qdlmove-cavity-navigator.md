# `qdlmove` Cavity Navigator

A map-based layer on top of `qdlmove` for moving between cavities. Branch: `leo/cavity-map`
(fork `LeoLiu0515/qdl-diamond`). It is `qdlmove` plus a map of the sample: click a cavity and the stage
goes there.

**What did not change:** the stage controls (Now / Go to / Set / Step / arrow keys), the YAML
configuration, and the commands sent to the micrometers and the NI-DAQ. They were compared with the
original `qdlmove` on simulated hardware and are the same.

**Not tested yet on the real stage and piezos.** Test in this order: (1) the old controls only,
compared with the original `qdlmove`; (2) a small Step on the piezos; (3) setup and clicking a cavity.

## Run it

### Test version (no hardware; any computer)

Needs Python 3 with tkinter and `numpy`, `PyYAML`, `pyserial`, `nidaqmx` (that is all; `nidaqmx` is only
imported, no NI driver is needed).

```
pip install numpy pyyaml pyserial nidaqmx
git clone -b leo/cavity-map https://github.com/LeoLiu0515/qdl-diamond.git
cd qdl-diamond
```

| | Windows | Mac / Linux |
|---|---|---|
| Example sample already set up | double-click `tools\run_qdlmove_sim_ready.bat` | `PYTHONPATH=src python tools/run_qdlmove_sim_ready.py` |
| Empty (first start) | double-click `tools\run_qdlmove_sim.bat` | `PYTHONPATH=src python tools/run_qdlmove_sim.py` |

The window title says *test version: simulated stage*. In this version the setup has two extra buttons,
**Use test data** (one reference cavity) and **Fill all with test data** (the whole setup), which move the
fake stage to where a made-up sample has the cavity. They do not exist with real hardware.
The `.bat` files use the conda environment `qdldiamond` of the lab PC if it exists, else the `python` on the PATH.
Test samples are kept in `sim_samples/`.

Tests: `pip install pytest`, then `PYTHONPATH=src python -m pytest tests -q` (23 tests).

### Real stage (lab PC)

1. Close any other `qdlmove` (one serial port, one program).
2. The program reads `src/qdlutils/applications/qdlmove/config_files/qdlmove_base.yaml` of **this** folder
   (COM ports, NI device, axis limits). Make it the same as the installed lab copy. The axes must be called
   `MicroX`, `MicroY`, `PiezoX`, `PiezoY`, `PiezoZ`.
3. Double-click `tools\run_qdlmove_real.bat`. It uses only this folder and changes nothing installed.

Everyone's samples are kept in `cavity_samples/` in the folder the program is started from (the `.bat` starts
it in the repository folder). Back it up before replacing the folder.

## Using it

**Start screen** ("Which sample is on the stage?"): pick your saved sample and press *Use this sample*, or set
up a *new sample*, or (for the sample that was on the stage last time) *Not moved: keep positions*.
*File > Choose Sample* (Cmd/Ctrl-O) and *File > New Sample* (Cmd/Ctrl-N) come back here.

**New sample:** name it, tick which sets it has, choose the set size, then choose **5 reference cavities** one at
a time: click a cavity on the map (any you can reach; far apart is more accurate), centre on its signal with
the stage and piezos, press *Save position*. After the fifth the setup is done.
What the five cavities did not measure (for example the stage cannot reach the lower sets) is filled in
from a typical layout of the lab's sample; the Done page says so, and far cavities are then less accurate.

**Same sample put back on the stage** (different place and angle): **3 reference cavities** are enough, because
the sample's layout was saved. The shift and the turn are worked out from them.

**After the setup:** click a cavity on the map. A saved cavity: the stage is put back exactly as it was
(micros and piezos). A cavity that is only worked out ("Estimated"): the micros go there and the piezo X, Y go
to 0. Fine-tune, then *Save here*. The white ring is where the beam is now. It is not drawn while the
reference cavities are being found (it would mean nothing yet).

**Step sizes:** Micros start at 50 (buttons 10, 50, 100), Piezos at 0.1 (0.1, 0.5, 1) um. A button sets X and Y
(and Z) together; the boxes can still be typed in.

Cavity names: set `11` = row 1, column 1 of the sets (first digit down, second across); `11A02` = set 11, line
A (A, B, C ... left to right), number 2 (counting down the line).

## How positions are worked out (`cavity_map.py`)

- **Beam position** = micros + piezos for x and y (`PIEZO_SIGN` in `cavity_panel.py` flips an axis if a piezo
  and its micro are opposite), and z = piezo z. Piezo X, Y, Z are written 0 when the program starts
  (the original `qdlmove` does this too).
- Every cavity is `O + i*Sd + j*Sr + (number-1)*u + line*v` (five 2-D vectors): `i, j` the set, `Sd, Sr` the step
  to the next set down / across, `u, v` the step to the next cavity down a line / to the next line.
  A least-squares fit to the saved cavities gives the vectors. The result is corrected by the residual at the
  nearest saved cavity.
- **Same sample:** the five vectors of the last full fit are saved (`layout`); only a rotation and a shift are
  fitted to the new reference cavities. Saved distances are checked against the layout (one cavity off is
  reported).
- **Not fully measured:** the missing directions come from a typical layout (`ROUGH_STEPS`), turned to fit,
  blended with what was measured (`_prior_fit`).
- z is a plane fitted to the saved z values (nearest value if fewer than 3).
- Sanity checks: the grid must be square within 12 degrees, steps at least 5 um, a set must fit between its
  neighbours, a cavity cannot be saved at the place of another saved one (the stage was not moved).
  A set of positions that fails is not used (the last page says why).
- Safety: every axis is range-checked before anything moves, a click moves piezo z by at most 10 um, and a
  failed move no longer leaves the controller stuck "busy" (this was a bug in the original).

## Files

`src/qdlutils/applications/qdlmove/`

| file | what |
|---|---|
| `cavity_map.py` | all the maths and the saving: `CavityMap` (one sample), `SampleLibrary` (all samples) |
| `cavity_panel.py` | `CavityControl`: ties the map to the stage (moving, saving, ranges, test version) |
| `calibration_wizard.py` | start screen, naming, ticking sets, set size, the reference cavities |
| `sample_map.py` | the map drawing (clicks, hover, ring, schematic while setting up) |
| `step_picker.py`, `switch.py` | the step buttons, the arrow-keys switch |
| `simulation.py` | made-up measurements for the test version |
| `application_gui.py`, `main.py`, `application_controller.py` | the original window and controllers, changed as little as possible (`main.py`: builds the new panels, Enter key sets a position, window title and minimum size; `application_controller.py`: the busy bug) |
| `style.py` | all colours and fonts |

`cavity_samples/<name>.yaml` holds one sample: name, last used, sets, set size, saved cavities (x, y = micro +
piezo, z, and the micro/piezo parts), and the layout. `cavity_samples/old/` has the copies made when a setup
was started over.
`tools/` has the launchers and `example_cavities.yaml` (positions from the 11/24 notes; two of the five are
made up).

## Known limits and ideas

- Not tested on real hardware. The piezo sign (`PIEZO_SIGN`) is an assumption.
- Window layout and fonts were only seen on a Mac; the Windows look is unchecked.
- Next steps agreed with Chunchi (12/2 meeting): find the dip and peak automatically and change grating,
  save the spectra with the right file name, fit Q automatically; trigger the spectrometer from Python
  (WinSpec/32 runs only on old Windows, the spectrometer PC is Windows 7); optional piezo-z autofocus.
- A `z` limit for arrow-key stepping does not exist (the original has none either); keep the piezo step small
  near the objective.

## Credits

Written by Leo Liu with Claude (Anthropic's AI assistant) as the coding assistant, at the request of
Chunchi Wu (12/2/2026 meeting). Not reviewed by the lab yet and not tested on the real stage.
