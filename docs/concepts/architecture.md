# Inside VHI

This page is for people who want to change VHI. The code is in the folder `blood/`: about 2,000 lines of
[Blood](https://github.com/anomalyco/blood), without a game engine.

## Three tasks

| Task | Does |
|---|---|
| Clock | Moves both hands 60 times a second. Each time, it reads the newest values and the keys, and sends one sample on each outlet. In between, it answers gRPC calls. |
| Window | Draws the newest pose, but only if something in the picture changed |
| Search | [Looks for streams](../reference/lsl-reference.md#where-vhi-looks) that are missing, and opens and closes them. |

The clock never waits for the other two. If the window is stuck, for example while somebody drags its edge, the streams and
the recording continue.

After a pause of more than 0.1 seconds, for example when the computer slept, the clock does not send the missed samples.

## Files

| File | Contents |
|---|---|
| `rig.blood` | Bones, values and degrees, the movements, the surface of the hand |
| `control.blood` | What the two hands do: movements, keys, streamed values, smoothing |
| `lsl.blood` | Streams in and out, the search, the settings for liblsl |
| `remote.blood` | Connections and calls over gRPC |
| `service.blood` | The answers to the eight calls |
| `clock.blood` | The clock, and what it shares with the window |
| `draw.blood`, `window.blood` | The picture, the window and its files |
| `main.blood` | Options, start and end |

`blood/generated/` is made from `proto/remote_control.proto`. MyoGestic has its own copy of that file.

## The hand model

The model is `models/WVRLeftHand_1106_ASCII.fbx`. VHI moves 16 of its joints, and the first bone of the thumb.

| Joint | Bone in the model | DOF |
|---|---|---|
| 0, wrist | `WaveBone_1` | `wrist.flexion` on X, `wrist.abduction` on Y, `wrist.rotation` on Z |
| 1 to 3, thumb | `WaveBone_3`, `4`, `5` | `thumb.flexion` on X, and for joint 1 also on Y. `thumb.abduction` on Z, for joints 1 and 2. |
| 4 to 6, index | `WaveBone_7`, `8`, `9` | `index` on X |
| 7 to 9, middle | `WaveBone_12`, `13`, `14` | `middle` on X |
| 10 to 12, ring | `WaveBone_17`, `18`, `19` | `ring` on X |
| 13 to 15, pinky | `WaveBone_22`, `23`, `24` | `little` on X |
| First bone of the thumb | `WaveBone_2` | `thumb.abduction` above 0, up to 45° |

`AT_PLUS_ONE` in `rig.blood` says how many degrees each joint turns at `+1`. VHI calculates the values that it sends from
the degrees that it shows.

For right hands, VHI mirrors the finished picture. The angles and the values stay the same.

## Drawing

Blood has a library for windows and flat shapes, but not for 3D. So VHI bends the surface of the hand, lights it, and sorts
its triangles from back to front. The graphics card draws them.

If two fingers push into each other, their edge can look ragged. You see this at the thumb of a streamed fist. Only the
picture is affected, not the values.
