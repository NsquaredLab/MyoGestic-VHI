"""What the Blood program promises beyond the contract, checked from outside."""

import contextlib
import math
import socket
import subprocess
import sys
import threading
import time

import grpc
import pylsl
import pytest
from conftest import VHI_BIN, window_of

LABELS = [
    "ThumbFlexion", "ThumbAbduction", "IndexFlexion", "MiddleFlexion", "RingFlexion",
    "PinkyFlexion", "WristFlexion", "WristAbduction", "WristRotation",
]


@pytest.fixture(scope="module")
def outlet(vhi_process):
    """`outlet(name)`: an open inlet on one of VHI's outlets and its full description."""
    opened = {}

    def get(name):
        if name not in opened:
            found = [s for s in pylsl.resolve_streams(wait_time=3.0) if s.name() == name]
            assert len(found) == 1, f"{len(found)} streams are named {name}"
            inlet = pylsl.StreamInlet(found[0])
            opened[name] = inlet, inlet.info(timeout=5.0)
        opened[name][0].flush()
        return opened[name]

    yield get
    for inlet, _ in opened.values():
        inlet.close_stream()


@contextlib.contextmanager
def feed(name, value, channels=1, per_second=60):
    """Publish a constant until the block ends, then 0 so the hand is back at rest.

    Yields a dict: change its "value" to publish something else.
    """
    out = pylsl.StreamOutlet(
        pylsl.StreamInfo(name, "Control", channels, per_second, "float32", f"test-{name}")
    )
    now = {"value": value, "stop": False}

    def push():
        chunk = max(1, per_second // 100)
        while not now["stop"]:
            out.push_chunk([[now["value"]] * channels] * chunk)
            time.sleep(chunk / per_second)

    thread = threading.Thread(target=push)
    thread.start()
    try:
        yield now
        now["value"] = 0.0
        time.sleep(0.5)
    finally:
        now["stop"] = True
        thread.join()


def wait_until(inlet, good, seconds=40.0):
    """The first sample that is `good`. A new stream is found within one 30 s wait."""
    end = time.monotonic() + seconds
    sample = None
    while time.monotonic() < end:
        sample, _ = inlet.pull_sample(timeout=1.0)
        if sample and good(sample):
            return sample
    pytest.fail(f"not seen in {seconds:.0f} s, last sample {sample}")


def watch(inlet, seconds):
    """Every sample of the next `seconds`, with its time stamp."""
    inlet.flush()
    end = time.monotonic() + seconds
    seen = []
    while time.monotonic() < end:
        sample, stamp = inlet.pull_sample(timeout=1.0)
        if sample:
            seen.append((sample, stamp))
    assert len(seen) > 30 * seconds
    return seen


def test_this_is_the_blood_build(v2):
    stub, pb2 = v2
    m = stub.GetControlManifest(pb2.GetControlManifestRequest(), timeout=5)
    assert (m.target_name, m.vocabulary_version, m.target_version) == (
        "Virtual Hand Interface", "2", "3.1.1",
    )
    assert len(m.capabilities) == 19


def test_silent_and_garbage_clients_do_not_disturb_others(v2, v2_pb2):
    """More connections than there is room for, one of them sending rubbish.

    A client that has been answered keeps its connection; a silent one makes room.
    """
    pb2, pb2_grpc = v2_pb2
    states = []
    with grpc.insecure_channel("127.0.0.1:50051") as channel:
        stub = pb2_grpc.RemoteControlStub(channel)
        stub.GetControlManifest(pb2.GetControlManifestRequest(), timeout=5)
        channel.subscribe(states.append)
        idle = [socket.create_connection(("127.0.0.1", 50051)) for _ in range(40)]
        try:
            idle[-1].sendall(b"GET / HTTP/1.1\r\n\r\n")
            for _ in range(64):
                t = time.monotonic()
                stub.GetControlManifest(pb2.GetControlManifestRequest(), timeout=5)
                assert time.monotonic() - t < 0.2
        finally:
            for s in idle:
                s.close()
    assert states == [grpc.ChannelConnectivity.READY]


def test_a_second_copy_says_the_port_is_taken(vhi_process):
    r = subprocess.run([VHI_BIN], capture_output=True, text=True, timeout=10)
    assert r.returncode == 1
    assert "50051" in r.stderr


@pytest.mark.parametrize(
    "name, source",
    [("VHI_Control", "control_hand_003_standard"), ("VHI_Predict", "predicted_hand_002")],
)
def test_both_outlets_describe_themselves(outlet, name, source):
    _, info = outlet(name)
    assert (info.source_id(), info.type(), info.channel_count(), info.nominal_srate()) == (
        source, "MyoGestic_9DVector", 9, 60.0,
    )
    assert info.channel_format() == pylsl.cf_float32
    assert info.get_channel_labels() == LABELS
    fields = {f: info.desc().child_value(f) for f in ("pose_convention", "wrist_axes", "config_file")}
    assert fields == {
        "pose_convention": "standard", "wrist_axes": "anatomical", "config_file": "built-in",
    }


def test_a_stream_moves_its_own_channel(outlet):
    inlet, _ = outlet("VHI_Predict")
    before, _ = inlet.pull_sample(timeout=2.0)
    with feed("vhi.prediction.ring", 0.5):
        after = wait_until(inlet, lambda s: abs(s[4] - 0.5) < 0.01)
    del before[4], after[4]
    assert after == before


def test_nan_and_infinity_are_dropped(outlet):
    inlet, _ = outlet("VHI_Predict")
    with feed("vhi.prediction.ring", 0.5) as now:
        wait_until(inlet, lambda s: abs(s[4] - 0.5) < 0.01)
        for bad in (float("nan"), float("inf")):
            now["value"] = bad
            assert {s[4] for s, _ in watch(inlet, 1.0)} == {0.5}


def test_a_stream_of_only_nan_is_still_there(outlet):
    """A model that fails for a while must not send the control hand back to rest."""
    inlet, _ = outlet("VHI_Control")
    with feed("vhi.control.pose.ring", 0.5) as now:
        wait_until(inlet, lambda s: abs(s[4] - 0.5) < 0.01)
        now["value"] = float("nan")
        assert {s[4] for s, _ in watch(inlet, 7.0)} == {0.5}


def test_a_stream_with_two_channels_is_ignored_and_named_once(vhi_process, outlet):
    inlet, _ = outlet("VHI_Predict")
    with feed("vhi.prediction.index", 0.5, channels=2), feed("vhi.prediction.middle", 0.5):
        wait_until(inlet, lambda s: abs(s[3] - 0.5) < 0.01)
        # Long enough for the next search.
        assert {s[2] for s, _ in watch(inlet, 8.0)} == {0.0}
    said = [x for x in vhi_process.log.read_text().splitlines() if "channel" in x and "vhi.prediction" in x]
    assert said == ["VHI does not use vhi.prediction.index: it has 2 channels, but needs 1"]


def test_a_fast_stream_does_not_slow_the_outlets(outlet):
    inlet, _ = outlet("VHI_Predict")
    with feed("vhi.prediction.index", 0.5, per_second=2000):
        wait_until(inlet, lambda s: abs(s[2] - 0.5) < 0.01)
        stamps = [t for _, t in watch(inlet, 5.0)]
    assert max(b - a for a, b in zip(stamps, stamps[1:])) < 0.05


def by_hand(method, request, timeout, cancel=False):
    """Send one call as grpcio never would, and return the open connection."""

    def frame(kind, flags, stream, body=b""):
        return len(body).to_bytes(3, "big") + bytes([kind, flags]) + stream.to_bytes(4, "big") + body

    fields = {
        ":method": "POST", ":scheme": "http", ":authority": "127.0.0.1:50051",
        ":path": f"/myogestic.remote.RemoteControl/{method}",
        "te": "trailers", "content-type": "application/grpc", "grpc-timeout": timeout,
    }
    head = b"".join(
        bytes([0, len(k)]) + k.encode() + bytes([len(v)]) + v.encode() for k, v in fields.items()
    )
    body = request.SerializeToString()
    sent = b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n" + frame(4, 0, 0) + frame(1, 4, 1, head)
    sent += frame(0, 1, 1, b"\0" + len(body).to_bytes(4, "big") + body)
    if cancel:
        sent += frame(3, 0, 1, (8).to_bytes(4, "big"))
    s = socket.create_connection(("127.0.0.1", 50051), timeout=2.0)
    s.sendall(sent)
    return s


def test_a_call_cancelled_at_once_does_nothing(v2, movements):
    stub, pb2 = v2
    request = pb2.StartRecordingTrajectoryRequest(movement=movements[1])
    with by_hand("StartRecordingTrajectory", request, "5S", cancel=True):
        time.sleep(0.3)
        state = stub.GetRecordingSessionState(pb2.GetRecordingSessionStateRequest(), timeout=5)
    stub.StopRecordingTrajectory(pb2.StopRecordingTrajectoryRequest(), timeout=5)
    assert not state.trajectory_running


def test_a_sweep_that_is_too_late_is_answered(v2):
    """grpcio gives up by itself. A client that doesn't would keep the call open for good."""
    _, pb2 = v2
    request = pb2.SweepControlRequest(name="vhi.prediction.index", duration_s=10.0)
    with by_hand("SweepControl", request, "300m") as s, s.makefile("rb") as answer:
        while True:
            head = answer.read(9)  # Times out after 2 s without a frame.
            answer.read(int.from_bytes(head[:3], "big"))
            if head[3] == 1 and int.from_bytes(head[5:], "big") == 1:
                break


def sweep(v2, name, seconds, both=False, timeout=40.0):
    """Start a sweep without waiting for it."""
    stub, pb2 = v2
    request = pb2.SweepControlRequest(name=name, duration_s=seconds, both_directions=both)
    return stub.SweepControl.future(request, timeout=timeout)


@pytest.mark.parametrize("how", ["cancelled", "too late"])
def test_an_abandoned_sweep_leaves_the_hand_at_rest(v2, outlet, how):
    inlet, _ = outlet("VHI_Predict")
    call = sweep(v2, "vhi.prediction.index", 10.0, timeout=5.0 if how == "too late" else 40.0)
    wait_until(inlet, lambda s: s[2] > 0.9, 5.0)
    if how == "cancelled":
        call.cancel()
    else:
        assert call.exception().code() == grpc.StatusCode.DEADLINE_EXCEEDED
    inlet.flush()
    wait_until(inlet, lambda s: s[2] == 0.0, 1.0)
    stub, pb2 = v2
    again = stub.SweepControl(pb2.SweepControlRequest(name="vhi.prediction.index", duration_s=0.2), timeout=5)
    assert again.completed, again.message


def test_a_second_sweep_is_refused_while_one_runs(v2):
    first = sweep(v2, "vhi.prediction.index", 2.0)
    time.sleep(0.3)
    second = sweep(v2, "vhi.prediction.ring", 1.0).result()
    assert not second.completed
    assert "already running" in second.message
    assert first.result().completed


def test_other_calls_are_answered_during_a_sweep(v2):
    stub, pb2 = v2
    running = sweep(v2, "vhi.prediction.index", 3.0)
    while not running.done():
        t = time.monotonic()
        stub.GetControlManifest(pb2.GetControlManifestRequest(), timeout=5)
        assert time.monotonic() - t < 0.2
        time.sleep(0.1)
    assert running.result().completed


@pytest.mark.parametrize("both", [False, True])
def test_a_sweep_takes_the_time_it_was_given(v2, both):
    t = time.monotonic()
    assert sweep(v2, "vhi.prediction.index", 3.0, both).result().completed
    assert 2.9 < time.monotonic() - t < 3.5


def test_a_sweep_measures_the_whole_turn_also_with_smoothing(v2):
    stub, pb2 = v2
    stub.SetPresentation(pb2.SetPresentationRequest(blend=True, blend_speed=1.0), timeout=5)
    try:
        reply = sweep(v2, "vhi.prediction.index", 0.5, both=True).result()
    finally:
        stub.SetPresentation(pb2.SetPresentationRequest(blend=False, blend_speed=5.0), timeout=5)
    assert [round(o.degrees_at_hi) for o in reply.observed] == [85, 75, 60]
    assert [round(o.degrees_at_lo) for o in reply.observed] == [-85, -75, -60]


def test_a_short_sweep_is_not_stretched(v2):
    """Its five waits are 40 ms each, which is not a whole number of turns."""
    took = []
    for _ in range(3):
        t = time.monotonic()
        assert sweep(v2, "vhi.prediction.index", 0.2, both=True).result().completed
        took.append(time.monotonic() - t)
    assert min(took) < 0.245, took


def test_abduction_tilts_towards_the_thumb(v2):
    reply = sweep(v2, "vhi.prediction.wrist.abduction", 1.0, both=True).result()
    assert [(o.element, round(o.degrees_at_hi), round(o.degrees_at_lo)) for o in reply.observed] == [
        ("WaveBone_1", 20, -20)
    ]


def test_control_calls_at_32_hz(v2):
    """MyoGestic sends its predictions one call after the other, 32 times a second."""
    stub, pb2 = v2
    slowest = 0.0
    for i in range(320):
        t = time.monotonic()
        value = 0.5 if i < 319 else 0.0
        assert stub.SetControl(
            pb2.SetControlRequest(continuous={"vhi.prediction.index": value}), timeout=5
        ).applied
        took = time.monotonic() - t
        slowest = max(slowest, took)
        time.sleep(max(0.0, 1 / 32 - took))
    assert slowest < 0.05


def test_numbers_that_are_none_do_no_harm(v2, outlet):
    """Infinite or not-a-number settings must not end up in the pose MyoGestic records."""
    stub, pb2 = v2
    bad = float("inf"), float("nan")
    inlet, _ = outlet("VHI_Control")
    try:
        for x in bad:
            stub.SetPresentation(pb2.SetPresentationRequest(blend=True, blend_speed=x), timeout=5)
            assert stub.StartRecordingTrajectory(
                pb2.StartRecordingTrajectoryRequest(
                    movement="Fist", frequency_hz=x, hold_time_s=x, rest_time_s=x
                ), timeout=5,
            ).applied
            for sample, _ in watch(inlet, 1.0):
                assert all(-1.0 <= v <= 1.0 for v in sample)
            stub.StopRecordingTrajectory(pb2.StopRecordingTrajectoryRequest(), timeout=5)
        assert sweep(v2, "vhi.prediction.index", 2.0).result().completed
    finally:
        stub.StopRecordingTrajectory(pb2.StopRecordingTrajectoryRequest(), timeout=5)
        stub.SetPresentation(pb2.SetPresentationRequest(blend=False, blend_speed=5.0), timeout=5)


@pytest.mark.slow
@pytest.mark.parametrize("window", ["open", "hidden", "minimised"])
def test_both_outlets_keep_60_hz(vhi_process, outlet, window):
    """A minute while predictions stream in as fast as MyoGestic sends them."""
    if window != "open" and sys.platform != "darwin":
        pytest.skip("only the Mac's window is moved by the test")
    inlets = [outlet(n)[0] for n in ("VHI_Control", "VHI_Predict")]
    if window != "open":
        window_of(vhi_process, window)
    out = pylsl.StreamOutlet(
        pylsl.StreamInfo("vhi.prediction.index", "Control", 1, 32, "float32", "sine")
    )
    stamps = [[], []]
    try:
        for inlet in inlets:
            inlet.pull_sample(timeout=5.0)
            inlet.flush()
        start = time.monotonic()
        while time.monotonic() - start < 60.5:
            out.push_sample([math.sin(2 * math.pi * (time.monotonic() - start))])
            time.sleep(1 / 32)
            for inlet, seen in zip(inlets, stamps):
                seen.extend(inlet.pull_chunk(timeout=0.0)[1])
    finally:
        if window != "open":
            window_of(vhi_process, "open")
    for seen in stamps:
        seen = [t for t in seen if t < seen[0] + 60.0]
        assert 3564 <= len(seen) <= 3636
        assert max(b - a for a, b in zip(seen, seen[1:])) < 0.05
