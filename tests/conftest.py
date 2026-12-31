"""Bring a VHI up and hand the tests a gRPC stub for its control service.

- The stubs come from ``proto/remote_control.proto`` via ``grpcio-tools`` into a
  temp directory. Generating them at session start means the test can never drift
  from the contract.
- VHI is the program built from ``blood/``: ``blood/build/vhi``, or the one that
  ``$VHI_BIN`` names. Each test file gets a fresh one.

A program that is already running is never used: someone may be recording with it.
A program that does not come up is a failure and not a skip.

Run it::

    cd blood && blood build -o build/vhi && cd ..
    uv run --group test pytest tests -v
"""

from __future__ import annotations

import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import time

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent

# Before anything loads liblsl, which reads its config once. VHI looks for streams on this
# machine only and ignores an inherited $LSLAPICFG, so the tests have to resolve the same
# way to see VHI's outlets, and the VHI launched below must not pick up a Connection
# setting saved on this machine.
os.environ["LSLAPICFG"] = os.environ["VHI_LSLAPICFG"] = str(REPO / "tests" / "lsl_api.cfg")
# The settings that someone chose in the window are kept in one of these, and stay out of the tests.
os.environ["XDG_CONFIG_HOME"] = os.environ["APPDATA"] = tempfile.mkdtemp(prefix="vhi-config-")
PROTO = REPO / "proto" / "remote_control.proto"
GRPC_PORT = 50051
STARTUP_TIMEOUT_S = 15.0
PROGRAM = "vhi.exe" if sys.platform == "win32" else "vhi"
VHI_BIN = pathlib.Path(os.environ.get("VHI_BIN") or REPO / "blood" / "build" / PROGRAM).resolve()


def _port_open(port: int = GRPC_PORT) -> bool:
    with socket.socket() as s:
        s.settimeout(0.4)
        return s.connect_ex(("127.0.0.1", port)) == 0


@pytest.fixture(scope="session")
def v2_pb2():
    """The generated v2 protobuf modules, built fresh from the proto."""
    pytest.importorskip("grpc", reason="grpcio is not installed")
    pytest.importorskip("grpc_tools", reason="grpcio-tools is not installed")

    out = pathlib.Path(tempfile.mkdtemp(prefix="vhi-v2-stubs-"))
    result = subprocess.run(
        [
            sys.executable, "-m", "grpc_tools.protoc",
            f"--proto_path={PROTO.parent}",
            f"--python_out={out}",
            f"--grpc_python_out={out}",
            str(PROTO),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"protoc failed:\n{result.stderr}"
    sys.path.insert(0, str(out))
    import remote_control_pb2 as pb2
    import remote_control_pb2_grpc as pb2_grpc

    return pb2, pb2_grpc


def start_vhi(*args: str, binary: pathlib.Path = VHI_BIN, env: dict | None = None):
    """Start a VHI, wait until it serves gRPC, and return the process. Its output is in `.log`."""
    if not binary.exists():
        pytest.fail("build it first: cd blood && blood build -o build/vhi")
    if _port_open():
        pytest.exit(f"port {GRPC_PORT} is taken, maybe by a VHI someone is using")
    log = pathlib.Path(tempfile.mkdtemp(prefix="vhi-run-")) / "vhi.log"
    with log.open("w") as handle:
        proc = subprocess.Popen(
            [str(binary), *args], stdout=handle, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, env=env,
        )
    proc.log = log
    deadline = time.monotonic() + STARTUP_TIMEOUT_S
    while not _port_open():
        if proc.poll() is not None:
            pytest.fail(f"VHI exited with code {proc.returncode}:\n{log.read_text()[-3000:]}")
        if time.monotonic() > deadline:
            proc.kill()
            pytest.fail(f"VHI did not serve gRPC in {STARTUP_TIMEOUT_S:.0f} s:\n{log.read_text()[-3000:]}")
        time.sleep(0.05)
    return proc


def window_of(proc, do: str) -> None:
    """On the Mac: "hidden", "minimised", "open" or "closed" for the program's window."""
    assert proc.poll() is None, f"VHI has ended with code {proc.returncode}: was it closed during the test?"
    act = {
        "hidden": "set visible to false",
        "minimised": 'set value of attribute "AXMinimized" of window 1 to true',
        "open": 'set visible to true\nset value of attribute "AXMinimized" of window 1 to false',
        "closed": 'click (first button of window 1 whose subrole is "AXCloseButton")',
    }[do]
    script = f'tell application "System Events" to tell (first process whose unix id is {proc.pid})\n{act}\nend tell'
    done = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=20)
    assert done.returncode == 0, done.stderr
    time.sleep(1.0)


def end_vhi(proc) -> None:
    """End a VHI whatever state it is in, and wait until its port is free."""
    if proc.poll() is None:
        proc.kill()
    proc.wait(timeout=30)
    while _port_open():
        time.sleep(0.05)


@pytest.fixture
def launch():
    """`start_vhi`, with every program it started ended after the test."""
    started = []

    def start(*args, **kwargs):
        started.append(start_vhi(*args, **kwargs))
        return started[-1]

    yield start
    for proc in started:
        end_vhi(proc)


@pytest.fixture(scope="module")
def vhi_process():
    """A VHI of this test file's own."""
    proc = start_vhi()
    yield proc
    end_vhi(proc)


@pytest.fixture(scope="module")
def v2(v2_pb2, vhi_process):
    """A v2 stub on a live VHI, plus the generated message module."""
    import grpc

    pb2, pb2_grpc = v2_pb2
    channel = grpc.insecure_channel(f"127.0.0.1:{GRPC_PORT}")
    stub = pb2_grpc.RemoteControlStub(channel)

    deadline = time.monotonic() + 30.0
    last: Exception | None = None
    while time.monotonic() < deadline:
        try:
            stub.GetControlManifest(pb2.GetControlManifestRequest(), timeout=3.0)
            break
        except Exception as e:  # noqa: BLE001 - retried until the deadline
            last = e
            time.sleep(0.5)
    else:
        pytest.fail(f"v2 service never answered GetControlManifest: {last!r}")

    yield stub, pb2
    channel.close()


@pytest.fixture(scope="module")
def movements(v2):
    """The movement names this build offers, discovered rather than assumed."""
    stub, pb2 = v2
    reply = stub.GetRecordingSessionState(pb2.GetRecordingSessionStateRequest(), timeout=5.0)
    return list(reply.available_movements)
