# The two hands

| | Control hand | Predicted hand |
|---|---|---|
| On the screen | Left, in skin colour | Right, in grey |
| Shows | The movement that the participant copies | What your model predicts |
| Moved by | Keys, commands, or `vhi.control.pose.…` streams | `vhi.prediction.…` streams, or `SetControl` |
| VHI sends its pose as | `VHI_Control` | `VHI_Predict` |

To train a regression model, use `VHI_Control` as the target. To see how well a model works, compare `VHI_Predict` with
`VHI_Control`.

Both hands are left hands at first. Press ++h++ for right hands. VHI remembers your choice. The streams stay the same, so
write down which side you showed.

## What moves the predicted hand

Each DOF has its own stream. VHI shows the newest value of each DOF and does not wait for the others. A DOF without new
values keeps its last value. So a program that sends only the index finger moves only the index finger.

If no values arrive, the hand is faded and the window says "No signal yet".

If your model's output is not steady, turn on [smoothing](../reference/configuration.md#in-the-window).

## What moves the control hand

Streams or movements can move the control hand, but never both at the same time.

| | Streams | Movements |
|---|---|---|
| Start | The first value on one of the nine `vhi.control.pose.…` streams | A key, or a command from a client |
| End | All nine streams were silent for 5 seconds | A stream starts |
| Use them for | [Your own poses](../how-to/stream-a-custom-pose.md) | The 17 movements below |

Streams come first. While they move the hand, the arrow keys and ++space++ do nothing, and VHI
[refuses](../reference/grpc-api.md#refused-commands) commands for movements. If a movement repeats for a recording, it ends.

At the start, all DOFs without a value are at rest. After the last value, the hand keeps its pose for 5 seconds. Then it
goes to rest. To put it at rest at once, send `0` for each DOF.

## Movements

| Group | Names |
|---|---|
| Whole hand | `Rest`, `Fist`, `TwoFingerPinch`, `ThreeFingerPinch`, `Pointing` |
| One finger bends | `Thumb`, `Index`, `Middle`, `Ring`, `Pinky` |
| One finger stretches | `ThumbExtension`, `IndexExtension`, `MiddleExtension`, `RingExtension`, `PinkyExtension` |
| Wrist | `WristUpDown`, `WristLeftRight` |

Each movement goes from rest to one end pose. The wrist movements go to one side only. `WristUpDown` extends the wrist, to
`-1` for `wrist.flexion`. `WristLeftRight` tilts the hand away from the thumb, to `-1` for `wrist.abduction`. No movement
turns the wrist.

You can't change the movements. A client can ask for their names with `GetRecordingSessionState`.

### Hold or repeat

| The hand should | Use | Good for |
|---|---|---|
| Go to the end pose and hold it | `SetControl` with `vhi.control.gesture` | A classifier, or one command |
| Close, hold, open, rest, and again | `StartRecordingTrajectory`, or ++arrow-down++ | Recordings for a regression model, which needs all values between rest and the end pose |

## While MyoGestic records

MyoGestic tells VHI when a recording starts and ends. During a recording, only ++b++ works in the window. Nobody can move
the control hand or change the settings there by accident. Clients and streams can still move the hand.

If MyoGestic stops without an end, the keys work again when no client is connected any more.
