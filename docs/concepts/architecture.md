# Architecture

VHI is one small program without a game engine. Its code is in `blood/`, about 1,800 lines, written in
[Blood](https://github.com/anomalyco/blood).

## Three tasks

```mermaid
flowchart LR
    subgraph vhi["VHI"]
        search["Search<br/>looks for streams"]
        clock["Clock<br/>60 turns a second"]
        window["Window<br/>draws, takes keys"]
    end
    search -- "open inlets" --> clock
    clock -- "newest pose" --> window
    window -- "keys" --> clock
    client["gRPC client"] <--> clock
    lslin["pose streams"] --> clock
    clock --> lslout["VHI_Control, VHI_Predict"]
```

The **clock** owns both hands and everything that moves them. Each of its 60 turns a second takes the newest sample of
every stream, answers gRPC calls, handles the keys, moves the hands on, and sends one sample on each outlet. Nothing in
it waits: calls and streams that have nothing to say are skipped.

The **window** draws the newest pose, and only if it changed. A window can get stuck for seconds, for example while
somebody drags its edge. Because the clock is a task of its own, streams and recordings don't notice.

The **search** asks for [streams that are still missing](lsl-streams.md#where-vhi-looks) and opens and closes the inlets,
because each of these can block for seconds.

After a pause, for example because the computer slept, the clock goes on from now. It doesn't send the missed samples.

## Files

| File | Does |
|---|---|
| `rig.blood` | bones, values to degrees and back, the movements, bending the hand's surface |
| `control.blood` | what the two hands do: movements, keys, streamed values, smoothing, and the settings of these |
| `lsl.blood` | streams in and out, the search, liblsl's settings |
| `remote.blood` | connections and calls over gRPC, without knowing what a call means |
| `service.blood` | the eight calls of `proto/remote_control.proto` |
| `clock.blood` | the 60 Hz task, and what it shares with the window |
| `draw.blood`, `window.blood` | the picture, the window and its files |
| `main.blood` | options, start and end |

The gRPC messages are generated from `proto/remote_control.proto` into `blood/generated/`. The `.proto` is the contract.
MyoGestic keeps its own copy and generates its Python code from that.

## The hand

Both hands on the screen are the same left hand, from `models/WVRLeftHand_1106_ASCII.fbx`. For right hands VHI mirrors
the finished picture, so no angle or streamed value depends on the side. The model has 26 bones named
`WaveBone_1` and so on. VHI moves the wrist, three joints per finger, and the thumb's metacarpal:

```text
index  joint                        bone in the model
  0    wrist                        WaveBone_1
  1-3  thumb  from the palm out     WaveBone_3 / 4 / 5
  4-6  index                        WaveBone_7 / 8 / 9
  7-9  middle                       WaveBone_12 / 13 / 14
 10-12 ring                         WaveBone_17 / 18 / 19
 13-15 pinky                        WaveBone_22 / 23 / 24
  -    thumb's metacarpal           WaveBone_2
```

A hand holds nine standard values. `AT_PLUS_ONE` in `rig.blood` says how many degrees each joint turns at `+1`, and the
[LSL reference](../reference/lsl-reference.md#the-nine-dofs) lists which value moves which joint. What an outlet sends is
computed back from the degrees that are shown.

## Drawing

Blood has a library for windows and flat shapes, but none for 3D. So VHI bends the hand's surface itself, lights each
corner, sorts the triangles from back to front and gives them to the window library, which draws them on the graphics
card. Colours and light are those of the Godot version, and `tests/pictures.py` compares the two.

Where two fingers push into each other, sorting whole triangles can leave a ragged edge. You can see it at the grey thumb
in a streamed fist. It is only in the picture: no value is affected.

A hand that streams at 32 poses a second is drawn 32 times a second, and a still one not at all.
