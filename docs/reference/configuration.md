# Configuration

Speed, times, smoothing, the side of the hands and the background are chosen in [the window](#in-the-window). For the rest there are options and one
variable.

## Options

| Option | Does |
|---|---|
| `--peer COMPUTER` | Looks for pose streams on that computer instead of this one. A name or an IPv4 address. |
| `--pictures DIR` | Saves pictures of the window into an existing folder and ends. For the tests; opens no window. |

On a Mac:

```bash
"VHI.app/Contents/MacOS/Virtual Hand Interface" --peer 192.168.0.20
```

`--peer` is about LSL only. The [gRPC calls](grpc-api.md) are answered on the same computer and nowhere else. Both
computers' firewalls must let TCP and UDP through on ports 16572 to 16604, or VHI finds nothing.

## Environment

| Variable | Does |
|---|---|
| `VHI_LSLAPICFG` | Path of a liblsl settings file to use instead of VHI's own. See [where VHI looks](../concepts/lsl-streams.md#where-vhi-looks). |

VHI ends with an error if the file is missing or empty. It can't tell whether the contents are right: from a broken file
liblsl silently takes its own defaults, and those search the whole network.

`LSLAPICFG` doesn't reach VHI. MyoGestic sets it for itself, and a program it starts would inherit it.

## In the window

++s++ opens the settings and closes them. Change them with the mouse. The left and right arrow keys move the slider that
was used last by one step.

| What | Default | In the window | Over gRPC |
|---|---|---|---|
| **Speed**: movements per second. Closing takes 1 / this, and so does opening | 0.5 Hz | 0.05 to 2 Hz | `StartRecordingTrajectory`, `frequency_hz` |
| **Hold**: time held closed | 1 s | 0 to 10 s | the same, `hold_time_s` |
| **Rest**: time at rest | 1 s | 0 to 10 s | the same, `rest_time_s` |
| **Smoothing** of the predicted hand | off | on or off | `SetPresentation`, `blend` |
| **Delay** of the smoothing | 0.2 s | 0.05 to 1 s | the same, `blend_speed`, which is 1 / this |
| Hands, left or right | left | ++h++ | - |
| Background, blue or dark | blue | ++b++ | - |

VHI remembers what is chosen in the window, in the folder `vhi` in `~/.config`, on Windows in `%APPDATA%`. The settings
are in `settings.json`; without that file the defaults come back.

A program can set the same values over gRPC. They count until somebody changes them again or VHI ends, and VHI doesn't
remember them. While MyoGestic records, the settings can't be opened.

!!! warning "The settings also count for recordings"
    `StartRecordingTrajectory` leaves a time alone if it gets a negative number, and the frequency if it gets 0 or less.
    MyoGestic's `start_trajectory` sends exactly that unless it is given times. Then the speed, hold and rest chosen in the
    window count, also those from last week. For the same recording every time, give all three.

!!! note "Recordings don't say which side was shown"
    A left and a right hand in the same pose have the same values, and "towards the thumb" is true for both. So the
    streams are the same too. Write the side down with every session.

!!! warning "Smoothing changes what is recorded"
    `VHI_Predict` carries the hand as it is shown, so with smoothing on it is calmer and later than the model's output. The
    window then says "Live, smoothed".

## Fixed

| | |
|---|---|
| gRPC | `127.0.0.1:50051`, without encryption |
| Outlets | `VHI_Control` and `VHI_Predict`, nine channels, 60 Hz |
| Inlets | one channel each, [named for their address](lsl-reference.md#inlets-consumed-by-vhi) |
| A stream counts as gone after | 5 s without a sample |

## Exit codes

| Code | Means |
|---|---|
| 0 | the window was closed, or somebody asked the program to stop |
| 1 | the port is taken, or the outlets can't be published |
| 2 | wrong options, a missing file, or no screen |

The reason is on standard error, so it shows only if VHI was started from a terminal or by MyoGestic.
