# gRPC calls

A client, such as MyoGestic, sends commands to VHI over gRPC. VHI answers each call. Python programs can use [MyoGestic's
client](../how-to/drive-from-myogestic.md).

| | |
|---|---|
| Address | `127.0.0.1:50051`, from the same computer only |
| Protocol | HTTP/2 without encryption |
| Service | `myogestic.remote.RemoteControl` |
| Definition | [`proto/remote_control.proto`](#the-definition) |

## The eight calls

| Call | Does |
|---|---|
| `GetControlManifest` | Lists everything that you can control. Call it first. |
| `SetControl` | Sets values of the predicted hand, or lets the control hand hold a movement |
| `StartRecordingTrajectory` | Repeats a movement of the control hand |
| `StopRecordingTrajectory` | Stops that and puts the hand at rest. It does not stop a movement that somebody started with ++arrow-down++. |
| `SetRecordingSession` | Says that a recording [starts or ends](../concepts/hands.md#while-myogestic-records) |
| `GetRecordingSessionState` | Lists all movements. Also tells which one is chosen, and if `StartRecordingTrajectory` repeats it. |
| `SetPresentation` | Turns the smoothing of the predicted hand on or off |
| `SweepControl` | Moves one DOF to its ends and tells which joints moved |

## The manifest

`GetControlManifest` returns 19 controls:

| Address | Kind | How you set it |
|---|---|---|
| Nine `vhi.prediction.…` | `CONTINUOUS`, from `lo` to `hi`, at rest at `rest` | An [LSL stream](lsl-reference.md) with the address as its name, or `SetControl` |
| Nine `vhi.control.pose.…` | `CONTINUOUS` | An LSL stream with the address as its name |
| `vhi.control.gesture` | `DISCRETE`, one of `states` | `SetControl` |

Take the addresses and the names of the movements from the manifest. A later VHI can have others.

**Check `vocabulary_version`.** VHI 3 reports `"2"`. If the number is lower, stop and tell the user, as MyoGestic does. VHI
can be older than your client, and without this check the hand does not move and nobody knows why. If VHI does not know this
call at all, the answer is `UNIMPLEMENTED`.

## Set a value or a movement

`SetControl` has two maps, and the key is always the address:

| Map | Address | Value |
|---|---|---|
| `continuous` | `vhi.prediction.…` | A number from `-1` to `1` |
| `discrete` | `vhi.control.gesture` | The name of a [movement](../concepts/hands.md#movements). Upper and lower case do not count. |

Use `continuous` only for a value now and then. For the output of a model, use streams. A stream that sends values replaces
what you set with `SetControl`.

## Refused commands

| Call | VHI refused it if | Reason |
|---|---|---|
| `SetControl` | `applied` is `false` | In `rejected`, for each address. VHI still sets the other addresses. |
| `StartRecordingTrajectory` | `applied` is `false` | In `message` |
| `SweepControl` | `completed` is `false` | In `message` |

These are the reasons:

| VHI says | Do |
|---|---|
| `… a control-pose stream is driving the control hand` | Stop all `vhi.control.pose.…` streams and wait 5 seconds. |
| `a recording trajectory is running …` or `a trajectory is already running …` | Call `StopRecordingTrajectory` first. |
| `no movement matches state …` | Use a name from `GetRecordingSessionState`. |
| `could not start …` | A stream moves the hand, or the name is wrong. This call needs the exact name, with upper and lower case. |
| `not renderable …` | Use a `vhi.prediction.…` address. The control hand takes values only from streams. |
| `… is not a discrete control …` | Use `vhi.control.gesture`. |
| `not finite` | Send a real number, not NaN or infinity. |
| `a sweep is already running …` | Wait until it is over. |

## Repeat a movement

`StartRecordingTrajectory` has four fields:

| Field | Means |
|---|---|
| `movement` | The exact name |
| `frequency_hz` | Speed. Closing takes 1 / `frequency_hz` seconds, and opening too. |
| `hold_time_s` | Seconds in the end pose |
| `rest_time_s` | Seconds at rest |

Always give all three numbers. A frequency of 0 or a time of `-1` keeps the [current
setting](configuration.md#in-the-window), and you do not know what that is. A time that you leave out of the message is 0
seconds. MyoGestic's `start_trajectory` sends `-1` for it.

## Smoothing

If the model's output jumps, the hand jumps too. There are three places to change that:

| Where | Does | Changes the command? |
|---|---|---|
| MyoGestic, for values | Smooths them before it sends them | Yes |
| MyoGestic, for a classifier (`debounce_s`) | Waits until a new state is stable | Yes |
| VHI, with `SetPresentation` | Moves the predicted hand gradually to each new value | No, only what you see and `VHI_Predict` |

VHI's smoothing can't repair an unstable classifier. Use `debounce_s` for that.

`blend_speed` is 1 divided by the [delay](configuration.md#in-the-window) in seconds. 0 keeps the current speed. Smoothing
can already be on, because VHI remembers its settings, and a client can't ask for them. If the hand must follow at once,
send `blend` = `false`.

## Check a control

`SweepControl` moves one DOF of the predicted hand from rest to `+1` and back. With `both_directions`, it also goes to `-1`.
It then answers with the joints that moved and their degrees around the axis of the DOF. Use it to check that a DOF moves
what its name says. At the end, the hand is at rest.

It takes `duration_s` seconds, from 0.2 to 30, or 2 if you give none. Only one sweep can run at a time. Stop your own
streams first, because they also move the hand.

## The definition

`proto/remote_control.proto` defines all calls and messages. MyoGestic makes its Python code from a copy of this file.

```protobuf
--8<-- "proto/remote_control.proto"
```
