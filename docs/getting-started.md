# Getting Started

From nothing to a moving hand.

## Install

With [MyoGestic](https://github.com/NsquaredLab/MyoGestic) installed, this gets the newest release for your computer and
puts it where MyoGestic looks for it:

```bash
python -m myogestic.tools.install_vhi
```

Without MyoGestic, download the file for your computer from the
[releases](https://github.com/NsquaredLab/MyoGestic-VHI/releases) and unpack it. Keep the files together: the program
needs the ones beside it.

| | File | Needs |
|---|---|---|
| Mac | `VHI-macos-arm64.zip` | Apple silicon, macOS 14.4 or newer |
| Windows | `VHI-windows-x64.zip` | 64-bit Windows 11 |
| Linux | `VHI-linux-x64.tar.gz` | x86-64, Ubuntu 24.04 or as new, a Vulkan driver |

Tested so far: macOS 27, and Ubuntu 24.04 on a virtual screen. On Windows 11 only how the hands are drawn, not yet the
window or the streams.

### Mac

macOS blocks a program from the internet that isn't signed by a registered developer. Allow it once, then open it:

```bash
xattr -dr com.apple.quarantine VHI.app
open VHI.app
```

### Windows

Windows may say that it protected your PC, because the program isn't signed. Click **More info**, then **Run anyway**.

### Linux

A desktop system usually has everything. If the program names a missing library, or no window opens:

```bash
sudo apt install libstdc++6 libwayland-client0 libxkbcommon0 libxcb1 libxcb-randr0 \
    libharfbuzz0b libfontconfig1 libfreetype6 mesa-vulkan-drivers
```

Start it with `./VHI.x86_64`. `./add-to-menu.sh` adds it with its icon to your applications menu.

VHI doesn't keep the screen on under Linux, so turn off the screen saver for a long session. On a Mac and on Windows the
screen stays on while VHI runs.

## See a hand move

When the window opens, both hands are at rest. VHI is waiting for input. Three ways to move them:

=== "Keyboard (left hand)"

    Click the window, then:

    | Key | Does |
    |---|---|
    | :material-arrow-left: / :material-arrow-right: | choose a movement; after the last comes the first |
    | :material-arrow-down: | start it: close, hold, open, rest, and again |
    | :material-arrow-up: | stop, back to rest |
    | ++space++ | freeze the hand where it is, or let it go again |
    | ++b++ | blue or dark background |
    | ++s++ | open or close the [settings](reference/configuration.md#in-the-window): speed, hold, rest and smoothing |

    While MyoGestic records, the keys for the hand and the settings do nothing.

=== "LSL (right hand)"

    From a copy of this repository, with [uv](https://docs.astral.sh/uv/) installed:

    ```bash
    uv run --group test python tests/test_lsl_sender.py
    ```

    It publishes the nine `vhi.prediction.*` streams, one per degree of freedom, and the right hand follows them. A real
    program publishes only the ones it drives. See [LSL streams](concepts/lsl-streams.md) for the names.

=== "gRPC (left hand)"

    Command the control hand by name. VHI declares `vhi.control.gesture` as a discrete control, so you map a name of your
    own onto it and select a state:

    ```python
    from myogestic.controls import ControlBus, load_control_map, resolve
    from myogestic.remote import RemoteTarget
    from myogestic.vhi import virtual_hand

    vhi = virtual_hand()
    client = vhi.control_client()
    controls = resolve(
        load_control_map({"dofs": {"gesture": "vhi.control.gesture"}}),
        client.capabilities(),          # needs VHI running
    )
    bus = ControlBus(controls, targets=[RemoteTarget(client=client, interface=vhi)])
    bus.select("gesture", "Fist")       # the control hand makes a fist and holds it
    ```

    The states come from VHI's own manifest, so `"Fist"` is a name it reported. See
    [Drive VHI from MyoGestic](how-to/drive-from-myogestic.md).

## Next steps

- Understand the parts → [Concepts](concepts/index.md)
- Connect it to MyoGestic → [Drive VHI from MyoGestic](how-to/drive-from-myogestic.md)
- Build it yourself → [Build](how-to/build-and-export.md)
