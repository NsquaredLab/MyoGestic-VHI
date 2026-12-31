<div align="center">

<a href="https://nsquaredlab.github.io/MyoGestic-VHI/"><img src="docs/images/vhi.gif" alt="VHI's window. The hand on the left makes a fist, a pinch and a pointing finger, and the grey hand on the right follows" width="720"></a>

# Virtual Hand Interface

**Two hands on the screen for EMG experiments.**

[Website](https://nsquaredlab.github.io/MyoGestic-VHI/) · [Get started](#get-started) · [Move the hand](#move-the-hand-from-your-program) · [Documentation](https://nsquaredlab.github.io/MyoGestic-VHI/overview/) · [MyoGestic](https://github.com/NsquaredLab/MyoGestic)

</div>

The participant copies the hand on the left. The grey hand on the right shows what your model predicts. [MyoGestic](https://github.com/NsquaredLab/MyoGestic) moves both hands, or you send poses from your own program over [LSL](https://labstreaminglayer.org).

- The hand to copy has 17 movements.
- Nine values move the grey hand: two for the thumb, one for each other finger, and three for the wrist.
- VHI sends the poses of both hands 60 times a second, so you can record them with your EMG.
- It shows left or right hands. Write down which, because the recording does not say it.
- On a Mac with M5 Pro, it uses 51 MB of memory and 1 % of a processor core at rest, and 170 MB and 8 % at 32 poses a second.

> [!WARNING]
> **Wrist abduction and rotation changed in version 3.0.** Do not mix recordings or models of them from before and after. See [Upgrading to VHI 3.0](docs/upgrading-to-v3.md).

## Get started

With MyoGestic, run this command. It puts VHI where MyoGestic looks for it.

```sh
python -m myogestic.tools.install_vhi
```

Without MyoGestic, download VHI, unpack it, and keep the files together. Then open `VHI.app` or `VHI.exe`, or run `./VHI.x86_64`.

| System | Download | Needs |
|---|---|---|
| Mac | [2.5 MB](https://github.com/NsquaredLab/MyoGestic-VHI/releases/latest/download/VHI-macos-arm64.zip) | Apple chip, macOS 14.4 or later |
| Windows | [2.7 MB](https://github.com/NsquaredLab/MyoGestic-VHI/releases/latest/download/VHI-windows-x64.zip) | 64-bit Windows 11 |
| Linux | [5.9 MB](https://github.com/NsquaredLab/MyoGestic-VHI/releases/latest/download/VHI-linux-x64.tar.gz) | 64-bit Intel or AMD, Ubuntu 24.04 or later, a Vulkan driver |

VHI is not signed by a registered developer. [macOS](docs/getting-started.md#mac) blocks the first start, and [Windows](docs/getting-started.md#windows) can show a warning.

The bottom of the window shows the keys.

## Move the hand from your program

Each value has its own LSL stream. This program bends the index finger of the grey hand. Install `pylsl`, and run it on the same computer as VHI.

```python
import time
from pylsl import StreamInfo, StreamOutlet

info = StreamInfo("vhi.prediction.index", "MyoGestic_Control", 1, 32, "float32", "my_model")
outlet = StreamOutlet(info)
while True:
    outlet.push_sample([1.0])
    time.sleep(1 / 32)
```

Values go from -1 to 1, and 0 is rest. Send only the streams that you need. [All names](docs/reference/lsl-reference.md#inlets---consumed-by-vhi)

MyoGestic uses [gRPC](docs/reference/grpc-api.md) to start movements and to tell VHI when it records.

## Build it yourself

VHI is written in [Blood](https://github.com/anomalyco/blood) 0.0.28. On a Mac:

```sh
blood/lib/fetch.sh osx-arm64   # once: gets liblsl
blood/build.sh                 # puts the app into blood/dist/
```

For Windows, Linux and the tests, see [Build](docs/how-to/build-and-export.md).

## Repository

| Folder | Contents |
|---|---|
| [`blood/`](blood) | The program |
| [`proto/`](proto/remote_control.proto) | The gRPC calls, for MyoGestic and other clients |
| [`docs/`](docs/overview.md), [`overrides/`](overrides) | The documentation and the front page of the website |
| [`tests/`](tests) | Tests that run the finished program |
| [`tools/`](tools) | Scripts that make the hand model and the icon |

The project started in [Virtual-Hand-Interface](https://github.com/NsquaredLab/Virtual-Hand-Interface).

## Issues, citation and license

Found a problem? [Open an issue](https://github.com/NsquaredLab/MyoGestic-VHI/issues). Tell us your system and what happened.

If you use VHI in your research, please cite the [MyoGestic paper](https://doi.org/10.1126/sciadv.ads9150).

<details>
<summary>BibTeX</summary>

```bibtex
@article{
    Sîmpetru2025,
    author = {Raul C. Sîmpetru  and Dominik I. Braun  and Arndt U. Simon  and Michael März  and Vlad Cnejevici  and Daniela Souza de Oliveira  and Nico Weber  and Jonas Walter  and Jörg Franke  and Daniel Höglinger  and Cosima Prahm  and Matthias Ponfick  and Alessandro Del Vecchio },
    title = {MyoGestic: EMG interfacing framework for decoding multiple spared motor dimensions in individuals with neural lesions},
    journal = {Science Advances},
    volume = {11},
    number = {15},
    pages = {eads9150},
    year = {2025},
    doi = {10.1126/sciadv.ads9150},
    URL = {https://www.science.org/doi/abs/10.1126/sciadv.ads9150},
    eprint = {https://www.science.org/doi/pdf/10.1126/sciadv.ads9150},
}
```

</details>

Made by the [n-squared lab](https://www.nsquared.tf.fau.de/) at FAU Erlangen-Nürnberg. [GPL-3.0 license](LICENSE). The release files also contain [other libraries](blood/THIRD-PARTY.txt).
