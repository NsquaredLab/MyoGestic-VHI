<div align="center">

<img src="icon.png" alt="MyoGestic-VHI" width="180" />

# MyoGestic-VHI

**Real-time 3D hand visualisation for HD-sEMG, driven over LSL and gRPC.**

[Documentation](docs/overview.md) ·
[MyoGestic](https://github.com/NsquaredLab/MyoGestic) ·
[N-squared Lab](https://www.nsquared.tf.fau.de/)

[![Docs](https://github.com/NsquaredLab/MyoGestic-VHI/actions/workflows/docs.yml/badge.svg)](https://github.com/NsquaredLab/MyoGestic-VHI/actions/workflows/docs.yml)
[![Release](https://github.com/NsquaredLab/MyoGestic-VHI/actions/workflows/release.yml/badge.svg)](https://github.com/NsquaredLab/MyoGestic-VHI/actions/workflows/release.yml)

</div>

---

VHI is the hand on the screen of the **[MyoGestic](https://github.com/NsquaredLab/MyoGestic)** stack: one small program for macOS, Windows and Linux. It shows two hands side-by-side: a **control hand** the operator cues with named movements, and a **predicted hand** driven continuously by an EMG model's output. Together they let an experimenter cue a movement and see what the myocontrol model predicts for it, frame by frame.

The download is 2 to 6 MB. On a Mac, VHI takes 51 MB of memory and 1 % of a processor core while the hands are still, and 170 MB and 8 % while they follow 32 poses a second.

![VHI in action: the control hand on the left holds the movement to copy, the grey predicted hand on the right follows a pose streamed live over LSL.](docs/images/vhi-overview.png)

## How it fits together

VHI talks to MyoGestic over two transports, each chosen for the kind of traffic it carries:

- **LSL** for **continuous time-series**: one stream per DOF, inbound — `vhi.prediction.*` drives the predicted hand (~32 Hz) and the optional `vhi.control.pose.*` drives the control hand — plus VHI's own `VHI_Control` / `VHI_Predict` outlets (60 Hz, nine channels each) so the experiment records what was actually shown on screen.
- **gRPC** for **discovery, discrete state and verification**: `GetControlManifest` publishes every control VHI exports, `SetControl` carries held states, `SweepControl` reports what the rig actually did, and the same service gates a recording session and drives its trajectories. VHI hosts the server in-process on `127.0.0.1:50051`; MyoGestic is the client.

`proto/remote_control.proto` is the wire contract for the gRPC side. It is deliberately generic — `myogestic.remote.RemoteControl` is the contract *any* remote target serves, and VHI is one implementation of it. MyoGestic vendors a copy and regenerates its Python stubs from it. The pre-2.0 `myogestic.vhi.v1.VhiControl` service is gone — see [Upgrading to VHI 2.0](docs/upgrading-to-v2.md).

**Coming from version 2?** The wrist moves differently since 3.0, so wrist recordings from before and after must not be mixed: see [Upgrading to VHI 3.0](docs/upgrading-to-v3.md).

## Quick start

With MyoGestic installed:

```bash
python -m myogestic.tools.install_vhi
```

Or unpack the file for your computer from the [releases](https://github.com/NsquaredLab/MyoGestic-VHI/releases) and start it. It needs a Mac with Apple silicon and macOS 14.4, Windows 11, or Ubuntu 24.04 (or as new) with a Vulkan driver. [Getting Started](docs/getting-started.md) has the details and says what was tested.

**←/→** choose a movement, **↓/↑** start and stop it, **space** freezes the hand, **H** changes between left and right hands, **B** switches the background.

### Drive it from your own EMG pipeline

Publish **one LSL stream per DOF**, named for that DOF's address and one `float32` channel wide:

```python
from pylsl import StreamInfo, StreamOutlet

info = StreamInfo("vhi.prediction.index", "MyoGestic_Control", 1, 32, "float32", "my_uid")
outlet = StreamOutlet(info)
outlet.push_sample([1.0])          # the predicted hand's index flexes; nothing else moves
```

Nine addresses drive the predicted hand — thumb flexion and abduction, index, middle, ring and little flexion, then wrist flexion, abduction and rotation. All nine render; there is no dead DOF on this rig. Publish only the ones you drive: there is no frame to fill in, and a DOF nobody publishes holds what it was last commanded to.

The address **is** the stream name — that is the whole of the inbound transport contract, and the manifest carries nothing further about the wire. A stream that resolves under one of those names and is not exactly one channel wide is refused rather than read at index 0.

Values are **standard**: `+1` is the direction the DOF's name denotes, so a closed fist is `[1, -1, 1, 1, 1, 1, 0, 0, 0]` across the nine — five flexions and an *ad*ducted thumb. Before 2.0 the same fist was `[-1, -1, …]` in VHI's own rig units. Rather than hard-code any of it, call `GetControlManifest`, check that its `vocabulary_version` is at least `"2"`, and publish under the addresses it lists — see [the LSL reference](docs/reference/lsl-reference.md#the-nine-dofs).

## Documentation

The docs live in [`docs/`](docs/) and are built with MkDocs Material via ProperDocs:

```bash
uv run --group docs properdocs serve      # browse at http://127.0.0.1:8000
```

- **[Getting Started](docs/getting-started.md)** — install it, see a hand move
- **[Concepts](docs/concepts/index.md)** — architecture, the two hands, LSL streams, the gRPC control plane, the movements
- **[How-to guides](docs/how-to/index.md)** — drive VHI from MyoGestic, stream a custom pose, build it
- **[Reference](docs/reference/index.md)** — the full gRPC API, every LSL stream, the program's options
- **[Troubleshooting](docs/troubleshooting.md)** — common failures and fixes

## Building it

VHI is written in [Blood](https://github.com/anomalyco/blood) 0.0.28. With Blood installed, on a Mac:

```bash
blood/lib/fetch.sh osx-arm64      # once: liblsl
blood/test.sh                     # the unit tests
blood/build.sh                    # the release file, into blood/dist/
```

[Build](docs/how-to/build-and-export.md) has Linux, Windows, the other tests and the release.

## Project history

Originally published as [`NsquaredLab/Virtual-Hand-Interface`](https://github.com/NsquaredLab/Virtual-Hand-Interface). That repository is preserved as a historical artefact; all new development lives here. The rename makes VHI's place in the MyoGestic stack explicit.

## License

GPL-3.0 — see [`LICENSE`](LICENSE). The release files also contain liblsl, Blood's libraries and, on Linux, wgpu-native; their licences are in the files, see [`blood/THIRD-PARTY.txt`](blood/THIRD-PARTY.txt).

## How to cite

VHI is part of the **MyoGestic** stack. If you use it in your research, please cite the MyoGestic [paper](https://www.science.org/doi/abs/10.1126/sciadv.ads9150):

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

Built by the **[N-squared Lab](https://www.nsquared.tf.fau.de/)** (Neuromuscular Physiology & Neural Interfacing) at Friedrich-Alexander-Universität Erlangen-Nürnberg.
