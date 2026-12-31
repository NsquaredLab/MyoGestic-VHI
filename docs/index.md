# Virtual Hand Interface

The **Virtual Hand Interface (VHI)** is a real-time 3D hand visualiser for
HD-sEMG (high-density surface electromyography) experiments, made by the
[N-squared Lab](https://www.nsquared.tf.fau.de/) at FAU Erlangen-Nürnberg. It is
one small program for macOS, Windows and Linux.

It renders **two hands** side by side:

- a **predicted hand** - driven continuously by your model's output, streamed
  in over [Lab Streaming Layer (LSL)](concepts/lsl-streams.md);
- a **control hand** - a ground-truth reference that plays predefined movements,
  or is itself stream-driven, and is commanded over a [gRPC control
  plane](concepts/grpc-control.md).

Together they let an experimenter *cue* a movement and *see* what a myocontrol
model predicts for it, frame by frame.

![The Virtual Hand Interface: the control hand on the left holds the movement to copy, the predicted hand on the right follows a model's output.](images/vhi-overview.png)

## How it fits together

![How VHI fits together with MyoGestic: MyoGestic's Operator GUI sends discrete commands over gRPC to VHI's Control hand; its Myocontrol model publishes one LSL stream per DOF, vhi.prediction.index and its siblings, to the Predicted hand; VHI publishes VHI_Control and VHI_Predict back over LSL.](images/architecture.svg){ style="max-width:780px;width:100%;display:block;margin:1em auto;" }

VHI splits its communication by *what kind of data it is*:

- **Continuous time-series** (hand poses, predictions) flow over **LSL** - so
  they land in the experiment's recording alongside the EMG, on one clock.
- **Discrete commands** ("hold a fist", "repeat this movement", "a recording starts") flow
  over **gRPC** - typed, acknowledged, with presence signalling.

Every DOF is its own LSL stream, named for its own address and one channel wide, so a
producer publishes only what it drives and the rest hold where they are - two producers
can even own different DOFs of the same hand.

MyoGestic can also drive the **control hand** continuously over LSL, via the
optional `vhi.control.pose.*` streams - useful for streaming custom poses
(data gloves, trajectory generators, …) instead of playing a named movement.
Publishing any one of them is the whole activation: the hand follows while samples keep
arriving and returns to its own movements when they stop - see
[What drives the control hand](concepts/control-hand-drivers.md).

See [gRPC control plane](concepts/grpc-control.md) for the why behind the
gRPC / LSL split.

## Where to go next

<div class="grid cards" markdown>

- :material-rocket-launch: **[Getting Started](getting-started.md)** -
  install it and see a hand move.

- :material-sitemap: **[Concepts](concepts/index.md)** -
  the two hands, the LSL streams, the gRPC control plane, what drives the
  control hand, and the movement set.

- :material-tools: **[How-to guides](how-to/index.md)** -
  drive VHI from MyoGestic, stream a custom pose, build it yourself.

- :material-book-open-variant: **[Reference](reference/index.md)** -
  the full gRPC API, every LSL stream, and what can be configured.

</div>

!!! warning "Coming from version 2?"
    The wrist moves differently since 3.0, so wrist recordings from before and
    after must not be mixed. See [Upgrading to 3.0](upgrading-to-v3.md).

!!! note "New here?"
    Start with [Getting Started](getting-started.md). If you are integrating
    VHI from MyoGestic, jump straight to
    [Drive VHI from MyoGestic](how-to/drive-from-myogestic.md).
