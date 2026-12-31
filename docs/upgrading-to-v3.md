# Upgrading to 3.0

VHI 3.0 is a new program with the same two hands. It needs neither Godot nor .NET. MyoGestic works with it as before: the
names of the streams, the gRPC calls and the values are those of 2.1.

!!! danger "Do not mix wrist recordings from before and after 3.0"
    Up to 2.1, the hand moved around the wrong axis for two DOFs of the wrist.

    | DOF | Up to 2.1 | Since 3.0 |
    |---|---|---|
    | `wrist.abduction` | The hand rolled | The hand tilts towards the thumb |
    | `wrist.rotation` | The hand turned like the hand of a clock | The hand turns about its long axis |

    The numbers in the streams are the same, but the participant copied another movement. So do not use a model from one
    version with recordings from the other. Wrist flexion did not change.

    MyoGestic does not save the version of VHI. **Write it down for each wrist session.**

## Find the version of a recording

If you saved `VHI_Control` or `VHI_Predict` with their metadata, for example as an XDF file, compare these entries:

| Entry | Up to 2.1 | Since 3.0 |
|---|---|---|
| `source_id` of `VHI_Control` | `control_hand_002_standard` | `control_hand_003_standard` |
| `source_id` of `VHI_Predict` | `predicted_hand_001` | `predicted_hand_002` |
| `wrist_axes` | Missing | `anatomical` |
| `config_file` | The path of the movement file | `built-in` |

If your program looks for a stream by its `source_id`, use the new one.

## Install

```bash
python -m myogestic.tools.install_vhi --force
```

[Get started](getting-started.md#install) says what your computer needs.

VHI 3 does not use `GODOT_BIN`. To start your own build, [build VHI](how-to/build-and-export.md) and set `VHI_PATH`.

## What is gone

| Gone | Use instead |
|---|---|
| The movement file `movements.toml` | The [17 movements](concepts/hands.md#movements), or [your own poses](how-to/stream-a-custom-pose.md) as streams |
| `PrecisionSphere`, `RockNRoll`, `Hook`, `PeaceSign`, `Pistol`, `ExtendedHand` | Your own poses as streams |
| The Connection setting (it was never in a release) | The option [`--peer COMPUTER`](reference/configuration.md#options) |
| The Android app | Nothing |

## What is new

| | 2.1 | 3.0 |
|---|---|---|
| Download | About 160 MB | 2 to 6 MB |
| Memory, hands still | 817 MB | 51 MB |
| Memory, 32 poses a second | 830 MB | 170 MB |
| One processor core, hands still | 19 % | 1 % |
| One processor core, 32 poses a second | 29 % | 8 % |

We measured the memory and the processor on a Mac with an M5 Pro.

- **The window says what to do**: the name of the movement, the current step, and a bar with the steps that follow. ++b++
  changes the background.
- **VHI remembers its settings.** ++s++ opens [speed, hold, rest and smoothing](reference/configuration.md#in-the-window).
  Smoothing is now a delay in seconds: 0.2 s is the old speed 5.
- **The thumb of a streamed pose looks different.** `thumb.flexion` also turns it towards the fingers, and `thumb.abduction`
  above 0 lifts it out of the palm. The numbers in the streams are the same as before.
- **`SweepControl` takes as long as you ask.** Before, it took up to one and a half times as long.
- **A stream ends a recording trajectory at once**, and `GetRecordingSessionState` says so.
- **VHI finds streams faster**: every 5 seconds while a client is connected.
