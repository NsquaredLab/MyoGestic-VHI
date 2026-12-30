"""What the Blood program promises beyond the contract, checked from outside."""

import socket
import subprocess
import time

from conftest import VHI_BIN


def test_this_is_the_blood_build(v2):
    stub, pb2 = v2
    m = stub.GetControlManifest(pb2.GetControlManifestRequest(), timeout=5)
    assert (m.target_name, m.vocabulary_version, m.target_version) == (
        "Virtual Hand Interface", "2", "3.0.0",
    )
    assert len(m.capabilities) == 19


def test_silent_and_garbage_clients_do_not_disturb_others(v2):
    """More connections than there is room for, one of them sending rubbish."""
    stub, pb2 = v2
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


def test_a_second_copy_says_the_port_is_taken(vhi_process):
    r = subprocess.run([VHI_BIN], capture_output=True, text=True, timeout=10)
    assert r.returncode == 1
    assert "50051" in r.stderr
