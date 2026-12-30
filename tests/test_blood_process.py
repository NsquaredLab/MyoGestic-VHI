"""Starting and ending the program. Every test here runs a program of its own."""

import signal
import time

import grpc


def manifest(v2_pb2):
    """Ask a running VHI for its manifest over a fresh connection."""
    pb2, pb2_grpc = v2_pb2
    with grpc.insecure_channel("127.0.0.1:50051") as channel:
        return pb2_grpc.RemoteControlStub(channel).GetControlManifest(
            pb2.GetControlManifestRequest(), timeout=5
        )


def stop(proc) -> float:
    """Ask the program to end and return how long that took."""
    t = time.monotonic()
    proc.send_signal(signal.SIGTERM)
    proc.wait(timeout=5)
    return time.monotonic() - t


def test_it_ends_cleanly_and_starts_again(launch, v2_pb2):
    for _ in range(2):
        proc = launch()
        assert len(manifest(v2_pb2).capabilities) == 19
        stop(proc)
        assert proc.returncode == 0, proc.log.read_text()[-2000:]
