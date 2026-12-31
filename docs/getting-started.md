# Get started

## Install

If you use [MyoGestic](https://github.com/NsquaredLab/MyoGestic), this command installs the newest VHI:

```bash
python -m myogestic.tools.install_vhi
```

Without MyoGestic, download the file for your system and unpack it. Keep the files together.

| System | Download | Needs |
|---|---|---|
| Mac | [VHI-macos-arm64.zip](https://github.com/NsquaredLab/MyoGestic-VHI/releases/latest/download/VHI-macos-arm64.zip) | Apple chip, macOS 14.4 or later |
| Windows | [VHI-windows-x64.zip](https://github.com/NsquaredLab/MyoGestic-VHI/releases/latest/download/VHI-windows-x64.zip) | 64-bit Windows 11 |
| Linux | [VHI-linux-x64.tar.gz](https://github.com/NsquaredLab/MyoGestic-VHI/releases/latest/download/VHI-linux-x64.tar.gz) | 64-bit Intel or AMD, Ubuntu 24.04 or later, a Vulkan driver |

We tested VHI on macOS 27, on Windows 11, and on Ubuntu 24.04 with a virtual screen.

### Mac

If you downloaded the file yourself, macOS blocks the first start. VHI is not signed by a registered developer. Allow it
once:

```bash
xattr -dr com.apple.quarantine VHI.app
open VHI.app
```

### Windows

Open `VHI.exe`. If Windows blocks it, click **More info**, then **Run anyway**. VHI is not signed.

### Linux

Start VHI with `./VHI.x86_64`. To put it into your applications menu, run `./add-to-menu.sh`.

If a library is missing or no window opens, install these packages:

```bash
sudo apt install libstdc++6 libwayland-client0 libxkbcommon0 \
    libxcb1 libxcb-randr0 libharfbuzz0b libfontconfig1 libfreetype6 \
    mesa-vulkan-drivers
```

Turn off the screen saver before a long session. On a Mac and on Windows, VHI keeps the screen on.

## Move the control hand

Click the window, then use the keys:

| Key | What it does |
|---|---|
| ++arrow-left++ ++arrow-right++ | Choose a movement |
| ++arrow-down++ | Start it. The hand closes, holds, opens, rests, and starts again. |
| ++arrow-up++ | Stop it. The hand goes to rest. |
| ++space++ | Freeze the hand. Press it again, and the hand goes to rest. |
| ++h++ | Change between left and right hands |
| ++b++ | Change the background: blue or dark |
| ++s++ | [Settings](reference/configuration.md#in-the-window): speed, hold, rest and smoothing |

While MyoGestic records, only ++b++ works.

## Move the predicted hand

This program bends the index finger. Install its library with `pip install pylsl`. Run the program on the same computer as
VHI.

```python
import time
from pylsl import StreamInfo, StreamOutlet

name = "vhi.prediction.index"
info = StreamInfo(name, "MyoGestic_Control", 1, 32, "float32", "my_model")
outlet = StreamOutlet(info)

while True:
    outlet.push_sample([1.0])
    time.sleep(1 / 32)
```

VHI can need about 30 seconds to find a new stream. Until then, the hand is faded and the window says "No signal yet".

Each DOF has its own stream. [LSL streams](reference/lsl-reference.md#the-nine-dofs) lists all nine.
