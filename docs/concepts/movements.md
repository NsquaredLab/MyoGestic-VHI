# Movements

While no control-pose stream [drives it](control-hand-drivers.md), the control hand shows one of **17 built-in
movements**:

> Rest, Thumb, Index, Middle, Ring, Pinky, Fist, TwoFingerPinch, ThreeFingerPinch, Pointing, ThumbExtension,
> IndexExtension, MiddleExtension, RingExtension, PinkyExtension, WristUpDown, WristLeftRight

A movement goes from rest to one end pose. It can [hold that pose or repeat](control-hand-drivers.md#held-state-or-a-swept-trajectory):
close, hold, open, rest.

The two wrist movements go to one side only. `WristUpDown` ends at `-1` of wrist flexion, which is extension, and
`WristLeftRight` at `-1` of wrist abduction, away from the thumb.

A movement isn't always what the nine streamed values would show. In the built-in fist, for example, the thumb lies over
the fingers. The [outlets](lsl-streams.md#outlets-what-vhi-publishes) still describe it with the nine values.

## Ask, don't guess

`GetRecordingSessionState` returns the names as `available_movements`, and `GetControlManifest` lists them as the states
of `vhi.control.gesture`. Take them from there, so your program follows if a later version has others. `SetControl`
ignores upper and lower case; `StartRecordingTrajectory` wants the exact name.

## Choosing one

In the window, ++arrow-left++ and ++arrow-right++ go through the list. After the last comes the first.

A program commands a movement by its name, with `SetControl` to hold it or `StartRecordingTrajectory` to repeat it. There
is no call for "the next one": the program goes through `available_movements` itself, in whatever order it wants.

## Other poses

The movements can't be changed. For any other pose, publish it as a stream: see
[Stream a custom pose](../how-to/stream-a-custom-pose.md). A single value is enough to take over the hand, and a program
that sends the same pose again and again holds it.
