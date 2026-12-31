# LSL streams

VHI uses [Lab Streaming Layer](https://labstreaminglayer.org) (LSL) for poses. It can read 18 streams and it sends two.

| Direction | Name | Contains |
|---|---|---|
| Into VHI | `vhi.prediction.` + DOF | One DOF of the predicted hand |
| Into VHI | `vhi.control.pose.` + DOF | One DOF of the control hand |
| Out of VHI | `VHI_Predict` | All nine DOFs of the predicted hand |
| Out of VHI | `VHI_Control` | All nine DOFs of the control hand |

## The nine DOFs

| DOF | At +1 | Channel in VHI's streams | Label |
|---|---|---|---|
| `thumb.flexion` | The thumb bends | 0 | `ThumbFlexion` |
| `thumb.abduction` | The thumb moves out of the plane of the palm | 1 | `ThumbAbduction` |
| `index` | The index finger bends | 2 | `IndexFlexion` |
| `middle` | The middle finger bends | 3 | `MiddleFlexion` |
| `ring` | The ring finger bends | 4 | `RingFlexion` |
| `little` | The pinky bends | 5 | `PinkyFlexion` |
| `wrist.flexion` | The wrist flexes by 30° | 6 | `WristFlexion` |
| `wrist.abduction` | The hand tilts towards the thumb by 20° | 7 | `WristAbduction` |
| `wrist.rotation` | Pronation by 179° | 8 | `WristRotation` |

`0` is rest, and `-1` is the opposite direction. The signs are the same in all streams, in both directions.

For example, the stream that bends the index finger of the predicted hand is `vhi.prediction.index`. A streamed fist is `1`
for `thumb.flexion` and the four fingers, and `-1` for `thumb.abduction`.

The wrist turns by 179° in each direction, not by 180°, because at 180° both directions look the same.

## Streams into VHI

| | |
|---|---|
| Name | Exactly the address, such as `vhi.prediction.index`. Upper and lower case count. |
| Channels | One, as `float32`. VHI ignores a stream with more channels and gives no message. |
| Type and rate | Your choice. VHI does not check them. MyoGestic uses 32 Hz. |
| Values | From `-1` to `1`. VHI limits larger values. It ignores NaN and infinity, but such a stream still counts as active. |
| Two streams with one name | VHI takes the one that started last. It keeps a stream that it already reads. |
| End | After 5 seconds without a value, VHI closes the stream and looks for the name again. |

Send only the DOFs that you need. A DOF without new values keeps its last value. Different programs can send different DOFs
of one hand. To put a DOF at rest, send `0`.

Keep sending, because VHI needs some seconds to find a new stream. It does not get the values from before that. [Get
started](../getting-started.md#move-the-predicted-hand) has a short program.

The control hand has [rules of its own](../concepts/hands.md#what-moves-the-control-hand): it follows streams or shows
movements.

## Streams out of VHI

VHI always sends both streams, also when its window is covered.

| | `VHI_Control` | `VHI_Predict` |
|---|---|---|
| Shows | The control hand | The predicted hand |
| Type | `MyoGestic_9DVector` | `MyoGestic_9DVector` |
| Channels | Nine `float32`, in the order above | Nine `float32`, in the order above |
| Rate | 60 Hz | 60 Hz |
| Source ID | `control_hand_003_standard` | `predicted_hand_002` |

They contain the pose of each hand, also with smoothing. The time of a sample is the time when VHI sent it, not when the
screen showed it. Your own streams contain what you sent. Record both, for example as an XDF file. If a stream comes from
another computer, correct its times with LSL's clock correction.

A movement can look slightly different from its nine values. In the built-in `Fist`, for example, the thumb lies over the
fingers.

Both streams have these entries in their metadata:

| Entry | Value | Means |
|---|---|---|
| `pose_convention` | `standard` | The signs are those in the table above. |
| `wrist_axes` | `anatomical` | The wrist moves as its DOFs are named. This entry is missing [before 3.0](../upgrading-to-v3.md). |
| `config_file` | `built-in` | The movements are part of the program. |

!!! note "What the streams do not contain"
    They do not say if you showed left or right hands. They also do not contain the gRPC commands. If you need the time of
    each command, let your client save it, together with the answer from VHI.

## Where VHI looks

VHI looks for streams **on this computer only**. To use the streams of another computer, start VHI with [`--peer
COMPUTER`](configuration.md#options).

Between two searches, VHI waits 5 seconds while a client is connected or while streams come and go. Otherwise it waits
longer each time, up to 30 seconds. The search itself takes a second or more.

VHI gives these settings to liblsl, the library behind LSL:

```ini
[ports]
IPv6 = disable

[multicast]
ResolveScope = machine
Interfaces = {127.0.0.1}

[lab]
KnownPeers = {127.0.0.1}
```

| Setting | Why |
|---|---|
| `IPv6`, `ResolveScope` | They keep the search off the network. Searches over Wi-Fi crashed Macs in our lab. |
| `Interfaces` | Without it, no search works any more after a network adapter was unplugged. |
| `KnownPeers` | Without it, liblsl 1.16 finds only one stream on this computer. |

To use settings of your own, see [`VHI_LSLAPICFG`](configuration.md#environment).

## Read VHI's streams

MyoGestic, and other programs with the normal settings of liblsl, find both streams without help. This also works from
another computer in the same network.

A program on the same computer can find only one of the two streams in these cases:

- A firewall blocks broadcasts, such as `ufw` on Ubuntu.
- The program looks only on its own computer (`ResolveScope = machine`) and uses liblsl 1.16 or 1.17.

Then put this into the liblsl settings of that program, for example into `~/lsl_api.cfg`, and start it again:

```ini
[lab]
KnownPeers = {127.0.0.1}
```

## Test programs

These programs are in the repository. Run them with `uv run --group test python tests/…`.

| Program | Does |
|---|---|
| `test_lsl_sender.py` | Sends all nine DOFs of the predicted hand, and moves seven of them |
| `test_all_streams.py` | Shows the rate and the newest pose of VHI's two streams |
| `test_stream_info.py` | Shows the type, the rate and the source ID of VHI's two streams |
