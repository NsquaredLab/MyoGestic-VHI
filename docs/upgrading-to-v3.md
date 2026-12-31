# Upgrading to VHI 3.0

VHI 3.0 is a new program with the same name, the same two hands and the same interface. It is written in
[Blood](https://github.com/anomalyco/blood) and needs neither Godot nor .NET. MyoGestic drives it unchanged: stream
names, gRPC calls and values are those of 2.1.

!!! danger "Wrist recordings from before and after must not be mixed"
    Up to 2.1 the hand moved around the wrong axis for two of the wrist's three controls. For **abduction** it rolled, and
    for **rotation** it turned like the hand of a clock. From 3.0 on it moves as the names say: abduction tilts the hand
    towards the thumb, and rotation turns it about its long axis.

    The numbers in the stream are the same, but the participant copied what they saw. So a recording of wrist abduction
    or rotation made with 2.1 shows another movement than one made with 3.0, and a model trained on the one must not be
    used or tested with the other. Wrist flexion and all fingers are unchanged.

    MyoGestic doesn't save which VHI made a recording. **Write the VHI version down with every wrist session.**

## How to tell a recording's version

If you record `VHI_Control` or `VHI_Predict` with their metadata, for example as an XDF file, the stream says it:

| | up to 2.1 | 3.0 |
|---|---|---|
| `source_id` of `VHI_Control` | `control_hand_002_standard` | `control_hand_003_standard` |
| `source_id` of `VHI_Predict` | `predicted_hand_001` | `predicted_hand_002` |
| `wrist_axes` in the metadata | missing | `anatomical` |
| `config_file` in the metadata | path of the movement file | `built-in` |

If a program of yours looks for a stream by its `source_id`, change the name there.

## Install it

```bash
python -m myogestic.tools.install_vhi --tag v3.0.0 --force
```

Or unpack a file from the [releases](https://github.com/NsquaredLab/MyoGestic-VHI/releases) and set `VHI_PATH` to the
folder that `VHI.app`, `VHI.exe` or `VHI.x86_64` is in. Starting VHI from its source folder through `GODOT_BIN` is over;
to run your own build, [build it](how-to/build-and-export.md) and set `VHI_PATH` to `blood/dist` on a Mac,
`blood/dist/linux` on Linux or `blood/dist/windows` on Windows.

| | You need |
|---|---|
| Mac | Apple silicon and macOS 14.4 or newer |
| Windows | 64-bit Windows 11 |
| Linux | x86-64, Ubuntu 24.04 or as new, and a Vulkan driver ([packages](getting-started.md#linux)) |

[Getting Started](getting-started.md#install) says on which of them it was tested.

## What is gone

| Gone | Instead |
|---|---|
| The Connection setting (never in a release) | The option [`--peer COMPUTER`](reference/configuration.md#options). |
| The movement file `movements.toml` | The [17 movements](concepts/movements.md) are built in. For any other pose, [stream it](how-to/stream-a-custom-pose.md). An old file is not read. |
| `PrecisionSphere`, `RockNRoll`, `Hook`, `PeaceSign`, `Pistol`, `ExtendedHand` | Nothing. They only showed with a movement file or a setting. |
| The Android app | Nothing. |

## What is new

- **Small and light.** The download is 2 to 6 MB instead of about 160 MB. On a Mac, still hands take 1 % of a processor
  core and 51 MB of memory, instead of 19 % and 817 MB. Hands that follow 32 poses a second take 8 % and 170 MB, instead
  of 29 % and 830 MB.
- **The window says what to do.** The name of the movement, what to do now, and a bar with the closing, holding, opening
  and resting still to come. While no prediction arrives, the grey hand is faded. ++b++ switches between a blue and a
  dark background.
- **The settings are remembered.** ++s++ opens [speed, hold, rest and smoothing](reference/configuration.md#in-the-window)
  along the bottom of the window. Smoothing is now set as a delay in seconds: 0.2 s is the speed 5 of before.
- **A sweep takes as long as asked.** Before, `SweepControl` took up to one and a half times as long.
- **An old trajectory can't stay behind.** When a pose stream takes over the control hand, a running recording trajectory
  ends at once, and `GetRecordingSessionState` says so.
- **Streams are found faster.** While a gRPC client is connected, VHI looks for missing streams every 5 s. A network
  adapter that is unplugged no longer stops it from finding any.
