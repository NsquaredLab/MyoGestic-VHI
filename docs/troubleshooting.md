# Troubleshooting

Common failures and what they mean.

## VHI ends at once, or doesn't start

Start it from a terminal: it says why.

| It says | Do |
|---|---|
| `Port 50051 is taken. Is another Virtual Hand Interface running?` | Close the other one. If you see none, look for it: `lsof -nP -iTCP:50051` on a Mac or Linux, `netstat -ano` with `50051` on Windows. |
| `hand.bin is missing. It belongs beside the program.` (or `logo.png`) | Unpack the release file again and keep its files together. |
| `LSL settings: can't use …` | The file that `VHI_LSLAPICFG` names is missing or empty. Without a file name, VHI couldn't write to the folder for temporary files. |
| `The window can't be opened. Is there a screen?` | VHI needs a desktop. Over SSH there is none. |
| `VHI_Control can't be published. Are too many LSL streams open?` | Close programs that publish LSL streams. |
| `error while loading shared libraries` (Linux) | Install the [packages](getting-started.md#linux). |
| `GLIBC_2.38 not found` (Linux) | The system is older than Ubuntu 24.04. |

On a Mac, "VHI is damaged" or "can't be opened" means that macOS blocks a program from the
internet: [allow it once](getting-started.md#mac).

## The control hand ignores a discrete DOF

**Symptom** - `SetControl` comes back with the DOF named in `rejected`.

Read the reason in `ControlAck.rejected["vhi.control.gesture"]`:

- *"no movement matches state …"* - there is no such [movement](concepts/movements.md).
  Call `GetRecordingSessionState` and use a name from `available_movements`.
- *"a control-pose stream is driving the control hand"* - something is publishing at
  least one `vhi.control.pose.*` stream, and a stream and a movement cannot both own the
  bones. **Any one of the nine is enough**, so look for all of them, not just the one you
  were driving. Stop publishing every one and the hand is yours again five seconds later.
  Watch for a *stale outlet left by an earlier process* - it keeps repeating its last
  sample and looks exactly like a live producer. See
  [What drives the control hand](concepts/control-hand-drivers.md).
- *"a recording trajectory is running …"* - stop it with `StopRecordingTrajectory`
  first; a recording is being aligned against it.

## The predicted hand isn't moving

- Are streams named for the DOFs you drive actually being published?
  `vhi.prediction.index` and its siblings — the **stream name is the address**, exactly as
  `GetControlManifest` reports it. Check with an LSL viewer or
  `tests/test_all_streams.py`.
- Stream names are case-sensitive and matched exactly. A typo is not an error anywhere:
  VHI simply goes on looking for a name nobody publishes.
- The window says "No signal yet" as long as no prediction arrives, and the hand is faded.
- The stream must be exactly **one channel** wide — see the next section.
- The stream must be on the same computer, or VHI started with
  [`--peer`](reference/configuration.md#options).

## A stream with the right name is ignored

VHI only opens streams that are exactly one channel wide. A producer that still publishes
the old nine-channel pose under the address of one DOF moves nothing. VHI doesn't read
channel 0 of it instead, because element zero of a nine-channel pose is the *thumb*, and
every DOF would show the thumb's value.

Publish one single-channel `float32` outlet per DOF, named for that DOF's address. See
[Stream a custom pose](how-to/stream-a-custom-pose.md) for a minimal producer.

## A client refuses to bind, naming the vocabulary version

**Symptom** — the client will not drive this target and says so at bind, quoting a
vocabulary version.

`GetControlManifest` reports a `vocabulary_version`; this build reports **`"2"`**, and a
client declares the oldest it can drive. MyoGestic declares a minimum of 2. Vocabulary `1`
was the manifest that described the transport with per-capability `stream_name` and
`channel` fields, before every DOF got a stream of its own.

The refusal is the *good* case. VHI and its clients are separately installed, so upgrading
one does not upgrade the other, and the alternative to a loud refusal is a pair that binds
happily and then does nothing: one side waiting for a stream shape the other stopped
publishing, no error on either, and a hand that never moves. Upgrade the older half — see
[Upgrading to VHI 2.0](upgrading-to-v2.md).

## Only some fingers move

That is not a fault. Each DOF is its own stream and a DOF nobody publishes **holds what
it was last commanded to** — there is no frame, so nothing waits for the DOFs that did
not deliver. Publish the missing addresses, or push `0` on them to put them at rest;
going silent is a different statement from commanding rest.

If a DOF is stuck where a *previous* run left it, its producer is likely still alive:
an LSL outlet repeats its last sample at its own rate, so a leftover process keeps that
one DOF pinned. Kill old producers before measuring anything.

## No LSL streams found at all

- Is the producer running, and on the same computer? VHI doesn't search the network. For a
  producer on another computer, start VHI with [`--peer COMPUTER`](reference/configuration.md#options).
- With `--peer`: both computers' firewalls must let TCP and UDP through on ports 16572 to
  16604.
- Does the stream's **name** match an address VHI exports? Read the address off
  `GetControlManifest` rather than typing it.
- Did you just start the producer? VHI looks again every 5 s while a gRPC client such as
  MyoGestic is connected, and otherwise at least every 30 s.

## MyoGestic finds only one of `VHI_Control` and `VHI_Predict`

A firewall on this computer drops the broadcasts that LSL searches with. `ufw` on Ubuntu
does when it is turned on. Tell MyoGestic to ask this computer directly: put this into
`~/lsl_api.cfg` and start it again.

```ini
[lab]
KnownPeers = {127.0.0.1}
```

## The control hand cycles when you wanted it held (or vice versa)

Two different RPCs, deliberately:

- A **discrete DOF** (`SetControl`) snaps to the movement's end pose and holds it -
  for classifier outputs.
- A **recording trajectory** (`StartRecordingTrajectory`) plays the open/close loop -
  for regression recording.

See [held state, or a swept trajectory](concepts/control-hand-drivers.md#held-state-or-a-swept-trajectory).

## The wrist moves differently than before

Since 3.0, wrist abduction tilts the hand and rotation turns it about its long axis, as the
names say. Up to 2.1 the two were swapped. Don't mix recordings from before and after: see
[Upgrading to VHI 3.0](upgrading-to-v3.md).

## The hands are left hands, and I need right ones

Click the window and press ++h++. Both hands change, and VHI remembers it. While MyoGestic records, the key does nothing.
VHI 3.0 and older have only left hands.

## The grey thumb has a ragged edge

In a streamed fist the thumb sinks into the index finger, and there the drawing can't tell
exactly which is in front. Only the picture is affected, no value.
