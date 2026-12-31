# Stream your own poses

The control hand has [17 movements](../concepts/hands.md#movements). To show any other pose, send it as LSL streams, for
example from a data glove, a script or a second model. The programs on this page need `pylsl`: `pip install pylsl`.

## Send a pose

Each DOF of the control hand has its own stream. Send only the ones that you need.

```python
import time
from pylsl import StreamInfo, StreamOutlet

def stream(dof):
    name = f"vhi.control.pose.{dof}"
    source = f"glove:{dof}"
    info = StreamInfo(name, "MyoGestic_Control", 1, 32, "float32", source)
    return StreamOutlet(info)

index = stream("index")
thumb = stream("thumb.flexion")

while True:
    index.push_sample([0.5])    # half bent
    thumb.push_sample([1.0])    # fully bent
    time.sleep(1 / 32)
```

`0` is rest and `1` is all the way. [The nine DOFs](../reference/lsl-reference.md#the-nine-dofs) lists all names and
directions.

## What to know

- **One stream is enough** to take over the control hand. The predicted hand does not change.
- **Keep sending**, also when the value stays the same. After 5 seconds without any value, the hand goes to rest.
- **To put a DOF at rest, send `0`.** If you only stop its stream and others continue, the DOF keeps its last value.
- **VHI refuses movements while you stream.** See [what moves the control
  hand](../concepts/hands.md#what-moves-the-control-hand).
- **Two programs can share the hand**, if each one sends different DOFs.
- **`VHI_Control` contains your poses**, so record that stream.

## Test a model with many poses

This program shows 729 combinations of the thumb and the fingers. That takes about 6 minutes. Start VHI first. The program
uses [MyoGestic](drive-from-myogestic.md#install) to [turn off the keys](../concepts/hands.md#while-myogestic-records)
that move the hand.

```python
import itertools
import time

from myogestic.vhi import virtual_hand
from pylsl import StreamInfo, StreamOutlet

THUMB = ["thumb.flexion", "thumb.abduction"]
DOFS = THUMB + ["index", "middle", "ring", "little"]

def stream(dof):
    name = f"vhi.control.pose.{dof}"
    source = f"sweep:{dof}"
    info = StreamInfo(name, "MyoGestic_Control", 1, 2, "float32", source)
    return StreamOutlet(info)

recording = virtual_hand().recording_client()
if not recording.set_recording_session(True):
    raise RuntimeError("VHI does not answer")

try:
    outlets = [stream(dof) for dof in DOFS]
    # Send rest until VHI reads all streams.
    end = time.monotonic() + 40
    while not all(outlet.have_consumers() for outlet in outlets):
        if time.monotonic() > end:
            raise RuntimeError("VHI does not read all streams")
        for outlet in outlets:
            outlet.push_sample([0.0])
        time.sleep(0.5)

    for pose in itertools.product([0.0, 0.5, 1.0], repeat=len(DOFS)):
        for outlet, value in zip(outlets, pose):
            outlet.push_sample([value])
        time.sleep(0.5)
finally:
    recording.set_recording_session(False)
    recording.stop()
```

Record `VHI_Control` and the output of your model. Align the two by their times, and calculate the error for each pose. Leave
out the time that the participant needs to change the pose.

The program waits until somebody reads its six streams, and that must be VHI. If you also record these six streams, start
your recorder after the first pose.
