# Overview

The Virtual Hand Interface (VHI) shows two hands on the screen. It is for experiments with electromyography (EMG), the
electrical signals of the muscles.

- The **control hand** is on the left. The participant copies it.
- The **predicted hand** is on the right, in grey. It shows what your model predicts.

![VHI's window. The control hand on the left points with the index finger, and the grey predicted hand on the right does the same.](images/vhi-overview.png)

VHI is a small program for macOS, Windows and Linux. The [N-squared Lab](https://www.nsquared.tf.fau.de/) at FAU
Erlangen-Nürnberg makes it. It works with [MyoGestic](https://github.com/NsquaredLab/MyoGestic) and with your own programs.

## How the parts fit

--8<-- "docs/images/parts.svg"

VHI uses two ways to talk to other programs:

| | Carries | Why |
|---|---|---|
| [LSL](reference/lsl-reference.md) | Poses, many times a second | LSL gives each value a time, so you can align the poses with the EMG. |
| [gRPC](reference/grpc-api.md) | Commands, such as "hold a fist" | VHI answers each command. If it refuses one, it says why. |

## Words

| Word | Means |
|---|---|
| DOF | A degree of freedom: one way in which a hand can move. Each hand has [nine](reference/lsl-reference.md#the-nine-dofs). |
| Pose | The nine values of a hand at one time |
| Movement | One of the [17 movements](concepts/hands.md#movements) that are built into VHI, such as `Fist` |
| Client | A program that sends commands to VHI over gRPC, such as MyoGestic |

## Where to go next

<div class="grid cards" markdown>

- **[Get started](getting-started.md)**

    Install VHI and move both hands.

- **[Use VHI with MyoGestic](how-to/drive-from-myogestic.md)**

    Start VHI from Python and send commands.

- **[Stream your own poses](how-to/stream-a-custom-pose.md)**

    Move the control hand with a data glove or a script.

- **[Upgrading to 3.0](upgrading-to-v3.md)**

    The wrist moves differently since version 3.0.

</div>
