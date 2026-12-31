# Settings and options

## In the window

Press ++s++ to open and close the settings. Move the sliders with the mouse. The left and right arrow keys move the slider
that you used last.

| Setting | Default | Range | Over gRPC |
|---|---|---|---|
| **Speed**: closing takes 1 / speed seconds, and opening too | 0.5 Hz | 0.05 to 2&nbsp;Hz | `StartRecordingTrajectory`, `frequency_hz` |
| **Hold**: time in the end pose | 1 s | 0 to 10 s | `StartRecordingTrajectory`, `hold_time_s` |
| **Rest**: time at rest | 1 s | 0 to 10 s | `StartRecordingTrajectory`, `rest_time_s` |
| **Smoothing** of the predicted hand | Off | On or off | `SetPresentation`, `blend` |
| **Delay** of the smoothing: with more, the hand follows more slowly | 0.2 s | 0.05 to 1&nbsp;s | `SetPresentation`, `blend_speed` = 1 / delay |
| **Side**, with ++h++ | Left | Left or right | Not available |
| **Background**, with ++b++ | Blue | Blue or dark | Not available |

VHI remembers what you choose in the window. What a client sets is valid until the next change or until VHI closes. While
MyoGestic records, you can't open the settings.

The settings are in the folder `~/.config/vhi`, on Windows in `%APPDATA%\vhi`. To go back to the defaults for the sliders
and the smoothing, delete `settings.json`.

!!! warning "The settings change your recordings"
    - **Speed, hold and rest** also apply to recordings. To get the same recording each time,
      [give all three](grpc-api.md#repeat-a-movement) in your client.
    - **Smoothing** changes `VHI_Predict`, because that stream contains the smoothed hand. While values arrive,
      the window then says "Live, smoothed".
    - **Left or right** is not in the recording. Write it down.

## Options

| Option | Does |
|---|---|
| `--peer COMPUTER` | Looks for pose streams on that computer instead of this one. Give a name or an IPv4 address. |
| `--pictures DIR` | Saves pictures in a folder that exists, without opening a window. It is for the tests. |

On a Mac, for example:

```bash
"VHI.app/Contents/MacOS/Virtual Hand Interface" --peer 192.168.0.20
```

For `--peer`, the firewalls of both computers must allow TCP and UDP on the ports 16572 to 16604. gRPC always works on the
same computer only.

## Environment

| Variable | Does |
|---|---|
| `VHI_LSLAPICFG` | The path of a settings file for liblsl. VHI uses it instead of [its own settings](lsl-reference.md#where-vhi-looks). |

If the file is missing or empty, VHI ends with an error. If its contents are wrong, liblsl gives no message and searches the
whole network. VHI ignores `LSLAPICFG`, because MyoGestic sets that for itself.

## Exit codes

| Code | Means |
|---|---|
| 0 | Somebody closed the window or stopped the program, or the pictures are saved |
| 1 | The port 50051 is taken, or VHI can't send its streams |
| 2 | Wrong options, a problem with a file, or no screen |

VHI writes the reason to standard error. To see it, start VHI from a terminal.
