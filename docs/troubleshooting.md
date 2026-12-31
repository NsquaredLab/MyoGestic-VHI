# Troubleshooting

## VHI does not start, or ends at once

Start VHI from a terminal to see the message.

| It says | Do |
|---|---|
| `Port 50051 is taken. Is another Virtual Hand Interface running?` | Close the other one. If you can't see it, look for it: `lsof -nP -iTCP:50051` on a Mac or Linux, `netstat -ano` on Windows. |
| `hand.bin is missing. It belongs beside the program.` (or `logo.png`) | Unpack the download again and keep the files together. |
| `LSL settings: can't use …` | If you set `VHI_LSLAPICFG`: VHI can't read that file, or it is empty. If not: VHI can't write to the folder for temporary files. |
| `The window can't be opened. Is there a screen?` | VHI needs a screen. A normal SSH session has none. |
| `VHI_Control can't be published. Are too many LSL streams open?` (or `VHI_Predict`) | Close other programs that send LSL streams. |
| `error while loading shared libraries` (Linux) | Install the [packages](getting-started.md#linux). |
| `GLIBC_2.38 not found` (Linux) | Your system is too old. Ubuntu 24.04 is new enough. |

If a Mac says that VHI is damaged or can't be opened, [allow it once](getting-started.md#mac).

## The predicted hand does not move

Check these points in this order:

1. **Does your program still send values?** It must send them all the time, not only once.
2. **Did you wait?** VHI can need about 30 seconds to find a new stream.
3. **Is the name exactly right?** For example `vhi.prediction.index`. VHI can't warn you about a wrong name.
4. **Does each stream have one channel?** VHI ignores other streams and writes one message for each. You see it in
   MyoGestic's launcher, or if you start VHI from a terminal.
5. **Is the program on the same computer?** If not, start VHI with [`--peer`](reference/configuration.md#options), and open
   the firewalls of both computers.

This program lists all LSL streams that it finds:

```python
from pylsl import resolve_streams

for stream in resolve_streams():
    print(stream.name())
```

## Only some fingers move

Each DOF has its own stream. A DOF without a stream keeps its last value. Send the missing DOFs, or send `0` to put them at
rest.

If a finger stays where an earlier test put it, look if that program still runs. Stop it.

## The control hand ignores my command

Read the reason in the answer. [Refused commands](reference/grpc-api.md#refused-commands) says what to do.

Look for a program that still sends a `vhi.control.pose.…` stream. One stream is enough to take over the hand.

## The control hand repeats, but it should hold (or the other way round)

`SetControl` holds a movement. `StartRecordingTrajectory` repeats it. See [hold or
repeat](concepts/hands.md#hold-or-repeat).

## MyoGestic finds only one of VHI's two streams

A firewall or the LSL settings of MyoGestic block the search. [Read VHI's
streams](reference/lsl-reference.md#read-vhis-streams) has the solution.

## MyoGestic refuses VHI because of its version

One of the two is too old for the other. Update both. To update VHI:

```bash
python -m myogestic.tools.install_vhi --force
```

## The wrist moves differently than before

Two DOFs of the wrist changed in VHI 3.0. Do not mix wrist recordings from before and after. See [Upgrading to
3.0](upgrading-to-v3.md).

## I need right hands

Click the window and press ++h++. This needs VHI 3.1 or later, and it does not work while MyoGestic records.

## The grey thumb has a ragged edge

This happens when the thumb pushes into a finger, for example in a streamed fist. Only the picture is affected, not the
values.
