"""What the Blood program promises beyond the contract, checked from outside."""

import contextlib
import socket
import subprocess
import threading
import time

import grpc
import pylsl
import pytest
from conftest import VHI_BIN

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
        "Virtual Hand Interface", "2", "3.0.0",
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


def test_a_stream_with_two_channels_is_ignored(outlet):
    inlet, _ = outlet("VHI_Predict")
    with feed("vhi.prediction.index", 0.5, channels=2), feed("vhi.prediction.middle", 0.5):
        wait_until(inlet, lambda s: abs(s[3] - 0.5) < 0.01)
        assert {s[2] for s, _ in watch(inlet, 2.0)} == {0.0}


def test_a_fast_stream_does_not_slow_the_outlets(outlet):
    inlet, _ = outlet("VHI_Predict")
    with feed("vhi.prediction.index", 0.5, per_second=2000):
        wait_until(inlet, lambda s: abs(s[2] - 0.5) < 0.01)
        stamps = [t for _, t in watch(inlet, 5.0)]
    assert max(b - a for a, b in zip(stamps, stamps[1:])) < 0.05
