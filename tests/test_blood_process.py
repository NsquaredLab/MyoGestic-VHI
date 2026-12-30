"""Starting and ending the program. Every test here runs a program of its own."""

import os
import re
import shutil
import signal
import sys
import time

import grpc
import pytest
from conftest import REPO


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
    # On Windows SIGTERM ends a program at once, without telling it.
    proc.send_signal(signal.CTRL_BREAK_EVENT if sys.platform == "win32" else signal.SIGTERM)
    proc.wait(timeout=5)
    return time.monotonic() - t


def test_it_ends_cleanly_and_starts_again(launch, v2_pb2):
    for _ in range(2):
        proc = launch()
        assert len(manifest(v2_pb2).capabilities) == 19
        stop(proc)
        assert proc.returncode == 0, proc.log.read_text()[-2000:]


def test_by_itself_it_searches_only_this_computer(launch, tmp_path):
    """Without this a search goes out over every network interface, which has crashed Macs."""
    # Safe also if VHI's own setting fails: this copy keeps the search on this computer too.
    copy = shutil.copy(REPO / "tests" / "lsl_api.cfg", tmp_path / "from_outside.cfg")
    env = {k: v for k, v in os.environ.items() if k != "VHI_LSLAPICFG"} | {"LSLAPICFG": str(copy)}
    proc = launch(env=env)
    end = time.monotonic() + 5.0
    loaded = None
    while not loaded and time.monotonic() < end:
        time.sleep(0.1)
        loaded = re.search(r"Configuration loaded from (.+)", proc.log.read_text())
    assert loaded, proc.log.read_text()[-2000:]
    ours = loaded[1].strip()
    assert ours != str(copy)
    assert "ResolveScope = machine" in open(ours).read()


@pytest.mark.parametrize("seconds", [0.3, 2.0, 7.0])
def test_it_ends_cleanly_while_searching(launch, seconds):
    proc = launch()
    time.sleep(seconds)
    assert stop(proc) < 5.0
    assert proc.returncode == 0, proc.log.read_text()[-2000:]
