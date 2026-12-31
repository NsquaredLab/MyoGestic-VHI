# Use VHI with MyoGestic

[MyoGestic](https://github.com/NsquaredLab/MyoGestic) has a client for VHI. It starts VHI, sends your model's output to the
predicted hand, and gives commands to the control hand.

## Install

```bash
pip install "myogestic[grpc]"
python -m myogestic.tools.install_vhi
```

MyoGestic needs Python 3.12 or later.

To use a VHI that you [built](build-and-export.md) or unpacked yourself, set `VHI_PATH` to the folder that contains
`VHI.app`, `VHI.exe` or `VHI.x86_64`.

## Move both hands

Start VHI, then this program. It bends the index finger of the predicted hand, and the control hand holds a fist.

```python
import time

from myogestic.controls import ControlBus, load_control_map, resolve
from myogestic.remote import RemoteTarget
from myogestic.vhi import virtual_hand

vhi = virtual_hand()
client = vhi.control_client()

# Your names on the left, VHI's addresses on the right.
control_map = load_control_map({
    "dofs": {
        "my_index": "vhi.prediction.index",
        "gesture": {"target": "vhi.control.gesture", "debounce_s": 0.1},
    }
})
controls = resolve(control_map, client.capabilities())
target = RemoteTarget(client=client, interface=vhi)
bus = ControlBus(controls, targets=[target], hz=32)

try:
    while True:
        bus.push({"my_index": 0.8, "gesture": "Fist"})
        time.sleep(1 / 32)
except KeyboardInterrupt:    # Ctrl+C
    pass
finally:
    bus.push({})       # puts both hands at rest
    time.sleep(0.5)    # until VHI has the last values
    bus.stop()
    client.stop()
```

In your own program, call `push` for each new prediction. **Always give all names.** `push` puts a name that is missing at
rest. It returns at once, so it does not slow down your program.

If VHI [refuses](../reference/grpc-api.md#refused-commands) a gesture, MyoGestic writes the reason to its log. It sends the
gesture again only after a change.

For a button, use `bus.select("gesture", "Fist")`. It does not wait for `debounce_s`. It also puts the other names at rest,
until the next `push`.

To start VHI from your own window, use MyoGestic's `ProcessLauncher`:

```python
from myogestic.vhi import virtual_hand
from myogestic.widgets import ProcessLauncher

processes = ProcessLauncher(virtual_hand().launcher())
# In each frame: processes.ui()
```

## Record

The recording client repeats a movement. It also [turns off the keys](../concepts/hands.md#while-myogestic-records) that move
the hand.

```python
from myogestic.vhi import virtual_hand

recording = virtual_hand().recording_client()
if not recording.set_recording_session(True):
    raise RuntimeError("VHI does not answer")

started = False
try:
    started = recording.start_trajectory(
        "Index", frequency_hz=0.5, hold_time_s=1.0, rest_time_s=1.0
    )
    if not started:
        raise RuntimeError("VHI refused the movement")
    input("Record now. Press Enter to stop.")
finally:
    if started:
        recording.stop_trajectory()
    recording.set_recording_session(False)
    recording.stop()
```

Each call waits for VHI's answer, for 3 seconds at most. It returns `False` if VHI refused or did not answer.

Give all three times. Without them, VHI uses its [current settings](../reference/configuration.md#in-the-window).

## Ask VHI

```python
from myogestic.vhi import virtual_hand

vhi = virtual_hand()
client = vhi.control_client()
recording = vhi.recording_client()

controls = client.capabilities()    # None if VHI does not answer
if controls is not None:
    for control in controls:
        print(control.address, control.kind)

state = recording.state()           # None if VHI does not answer
if state is not None:
    print(list(state.available_movements))
    print(state.current_movement, state.trajectory_running)

recording.stop()
client.stop()
```

## Examples

The MyoGestic repository has complete programs:

| Program | Shows |
|---|---|
| `examples/start_here/myocontrol.py` | Record, train and predict, with classification or regression |
| `examples/synthetic/emg_regression.py` | A regression model that moves the predicted hand |
| `examples/synthetic/emg_classification.py` | A classifier that selects movements |
| `examples/synthetic/vhi_control_hand.py` | Sliders that move the control hand |

Each file says how to start it.
