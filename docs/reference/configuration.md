# Configuration

VHI has no settings file and no settings window. What can be chosen is on this page.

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

## While it runs

| What | Default | How to change it |
|---|---|---|
| Movements per second (closing or opening takes 1 / this) | 0.5 Hz | `StartRecordingTrajectory`, `frequency_hz` |
| Time held closed | 1 s | the same, `hold_time_s` |
| Time at rest | 1 s | the same, `rest_time_s` |
| Smoothing of the predicted hand | off | `SetPresentation`, `blend` and `blend_speed` |
| Background, blue or dark | blue | ++b++ in the window. VHI remembers it. |

`StartRecordingTrajectory` leaves a time alone if it gets a negative number, and the frequency if it gets 0 or less. The
keyboard uses the same three values.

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
