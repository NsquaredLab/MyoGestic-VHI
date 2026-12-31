"""Starting and ending the program. Every test here runs a program of its own."""

import os
import re
import shutil
import signal
import subprocess
import sys
import time

import grpc
import pylsl
import pytest
from conftest import REPO, VHI_BIN, window_of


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
    if sys.platform == "win32":
        # A program without a console gets no signals. This closes its window.
        subprocess.run(["taskkill", "/PID", str(proc.pid)], check=True)
    else:
        proc.send_signal(signal.SIGTERM)
    proc.wait(timeout=5)
    return time.monotonic() - t


def test_it_ends_cleanly_and_starts_again(launch, v2_pb2):
    for _ in range(2):
        proc = launch()
        assert len(manifest(v2_pb2).capabilities) == 19
        stop(proc)
        assert proc.returncode == 0, proc.log.read_text()[-2000:]


def test_the_settings_of_the_last_time_count_until_a_client_sets_others(launch, v2_pb2, tmp_path):
    pb2, pb2_grpc = v2_pb2
    (tmp_path / "vhi").mkdir()
    kept = tmp_path / "vhi" / "settings.json"
    text = '{"speed":0.5,"hold":1.0,"rest":1.0,"smoothing":true,"delay":1.0}'
    kept.write_text(text)
    env = os.environ | {"XDG_CONFIG_HOME": str(tmp_path), "APPDATA": str(tmp_path)}

    def halfway(early) -> int:
        """How many samples of a jump to 1 are on the way there."""
        proc = launch(env=env)
        with grpc.insecure_channel("127.0.0.1:50051") as channel:
            stub = pb2_grpc.RemoteControlStub(channel)
            if early:
                # As soon as the program answers, before the window is there.
                stub.SetPresentation(pb2.SetPresentationRequest(blend=False), timeout=5)
            found = [s for s in pylsl.resolve_streams(wait_time=3.0) if s.name() == "VHI_Predict"]
            inlet = pylsl.StreamInlet(found[0])
            inlet.pull_sample(timeout=5.0)
            stub.SetControl(pb2.SetControlRequest(continuous={"vhi.prediction.index": 1.0}), timeout=5)
            time.sleep(1.0)
            seen = [s[2] for s in inlet.pull_chunk(timeout=0.0)[0]]
            inlet.close_stream()
        stop(proc)
        assert max(seen) > 0.5
        return sum(0.01 < v < 0.99 for v in seen)

    assert halfway(early=False) > 30
    assert halfway(early=True) == 0
    # What a client sets is not kept.
    assert kept.read_text() == text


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


#: Starts a 10 s sweep and waits for it. Its arguments: the folder with the stubs.
SWEEPER = """
import sys
sys.path.insert(0, sys.argv[1])
import grpc, remote_control_pb2 as pb2, remote_control_pb2_grpc as pb2_grpc
stub = pb2_grpc.RemoteControlStub(grpc.insecure_channel("127.0.0.1:50051"))
stub.SweepControl(pb2.SweepControlRequest(name="vhi.prediction.index", duration_s=10.0), timeout=30)
"""


def test_a_client_that_dies_mid_sweep(launch, v2_pb2):
    pb2, pb2_grpc = v2_pb2
    launch()
    found = [s for s in pylsl.resolve_streams(wait_time=3.0) if s.name() == "VHI_Predict"]
    inlet = pylsl.StreamInlet(found[0])

    def reaches(good, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            sample, _ = inlet.pull_sample(timeout=1.0)
            if sample and good(sample[2]):
                return True
        return False

    inlet.pull_sample(timeout=5.0)
    client = subprocess.Popen([sys.executable, "-c", SWEEPER, os.path.dirname(pb2.__file__)])
    try:
        assert reaches(lambda v: v > 0.9, 10.0)
    finally:
        client.kill()
        client.wait()
    inlet.flush()
    assert reaches(lambda v: v == 0.0, 1.0)
    with grpc.insecure_channel("127.0.0.1:50051") as channel:
        reply = pb2_grpc.RemoteControlStub(channel).SweepControl(
            pb2.SweepControlRequest(name="vhi.prediction.index", duration_s=1.0), timeout=10
        )
    assert reply.completed, reply.message
    inlet.close_stream()


@pytest.mark.skipif(sys.platform == "win32", reason="Windows can't pause a program")
def test_a_pause_sends_no_burst(launch):
    """After a sleeping computer wakes up, old samples must not arrive all at once."""
    proc = launch()
    found = [s for s in pylsl.resolve_streams(wait_time=3.0) if s.name() == "VHI_Predict"]
    inlet = pylsl.StreamInlet(found[0])
    inlet.pull_sample(timeout=5.0)
    proc.send_signal(signal.SIGSTOP)
    time.sleep(5.0)
    inlet.flush()
    proc.send_signal(signal.SIGCONT)
    time.sleep(1.0)
    assert 50 <= len(inlet.pull_chunk(timeout=0.0)[0]) <= 66
    inlet.close_stream()


def test_a_client_that_connects_late_is_not_kept_waiting(launch, v2_pb2):
    """Alone, VHI waits up to 30 s between two searches. With a client it goes on every 5 s."""
    pb2, pb2_grpc = v2_pb2
    launch()
    found = [s for s in pylsl.resolve_streams(wait_time=3.0) if s.name() == "VHI_Predict"]
    inlet = pylsl.StreamInlet(found[0])
    inlet.pull_sample(timeout=5.0)
    # It searches 0, 6, 17 and 38 s after its start. This is just after the third.
    time.sleep(17.0)
    info = pylsl.StreamInfo("vhi.prediction.index", "Control", 1, 32, "float32", "late")
    with grpc.insecure_channel("127.0.0.1:50051") as channel:
        pb2_grpc.RemoteControlStub(channel).GetControlManifest(
            pb2.GetControlManifestRequest(), timeout=5
        )
        out = pylsl.StreamOutlet(info)
        end = time.monotonic() + 9.0
        reached = False
        while not reached and time.monotonic() < end:
            out.push_sample([1.0])
            time.sleep(1 / 32)
            reached = any(s[2] > 0.9 for s in inlet.pull_chunk(timeout=0.0)[0])
    assert reached
    inlet.close_stream()


def test_the_newest_of_two_equal_streams_wins(launch):
    """A stopped app can leave its streams behind, and VHI must not follow those."""
    names = [f"vhi.prediction.{n}" for n in ("index", "middle", "ring", "wrist.flexion")]
    outs = []
    for source in ("left behind", "in use"):
        outs.append([
            pylsl.StreamOutlet(pylsl.StreamInfo(n, "Control", 1, 32, "float32", f"{source} {n}"))
            for n in names
        ])
        time.sleep(0.2)
    launch()
    found = [s for s in pylsl.resolve_streams(wait_time=3.0) if s.name() == "VHI_Predict"]
    inlet = pylsl.StreamInlet(found[0])
    end = time.monotonic() + 10.0
    sample = None
    while time.monotonic() < end:
        for out, value in zip(outs, (-0.5, 0.5)):
            for o in out:
                o.push_sample([value])
        time.sleep(1 / 32)
        for sample in inlet.pull_chunk(timeout=0.0)[0]:
            pass
    assert [round(sample[i], 1) for i in (2, 3, 4, 6)] == [0.5] * 4
    inlet.close_stream()


def test_a_second_copy_never_searches(launch):
    launch()
    r = subprocess.run([str(VHI_BIN)], capture_output=True, text=True, timeout=10)
    assert r.returncode == 1
    # liblsl says this as soon as it is used.
    assert "Configuration loaded" not in r.stderr


def test_streams_that_cant_be_opened_are_named(tmp_path):
    cfg = tmp_path / "one_port.cfg"
    cfg.write_text(
        (REPO / "tests" / "lsl_api.cfg").read_text().replace(
            "[ports]", "[ports]\nBasePort = 17572\nPortRange = 1\nAllowRandomPorts = false"
        )
    )
    env = os.environ | {"VHI_LSLAPICFG": str(cfg)}
    r = subprocess.run([str(VHI_BIN)], capture_output=True, text=True, timeout=15, env=env)
    assert r.returncode == 1
    assert "VHI_Predict can't be published" in r.stderr


def refused(*args, binary=VHI_BIN, **env):
    """Run the program with something wrong and return what it says."""
    r = subprocess.run(
        [str(binary), *args], capture_output=True, text=True, timeout=10, env=os.environ | env
    )
    assert r.returncode == 2, r.stderr
    return r.stderr


def test_a_missing_settings_file_is_named(tmp_path, monkeypatch):
    """liblsl would go on with its own settings, and those search the whole network."""
    # Safe also if VHI doesn't check: liblsl then takes this file from the current folder.
    shutil.copy(REPO / "tests" / "lsl_api.cfg", tmp_path)
    monkeypatch.chdir(tmp_path)
    path = tmp_path / "gone.cfg"
    assert str(path) in refused(VHI_LSLAPICFG=str(path))
    path.write_text("")
    assert str(path) in refused(VHI_LSLAPICFG=str(path))


@pytest.mark.parametrize("args", [["--peer", "lab pc"], ["--peer", ""], ["--peer"]])
def test_a_wrong_peer_is_refused(args):
    assert "--peer needs a computer's name or IP address" in refused(*args)


def test_an_unknown_option_is_refused():
    assert "--peer COMPUTER" in refused("--fullscreen")


@pytest.mark.parametrize("name", ["hand.bin", "logo.png"])
def test_a_missing_file_is_named(tmp_path, name):
    # In the Mac app the files are in Resources, beside the program's folder.
    root = VHI_BIN.parent.parent if VHI_BIN.parent.name == "MacOS" else VHI_BIN.parent
    copy = shutil.copytree(root, tmp_path / "vhi")
    next(copy.rglob(name)).unlink()
    assert name in refused(binary=copy / VHI_BIN.relative_to(root))


@pytest.mark.skipif(sys.platform == "win32", reason="a shell script for Linux")
def test_the_menu_entry_is_the_one_of_the_window(tmp_path):
    """Wayland finds the icon by the entry's file name, X11 by its StartupWMClass."""
    script = shutil.copy(REPO / "blood" / "add-to-menu.sh", tmp_path)
    subprocess.run(["sh", script], check=True, env=os.environ | {"XDG_DATA_HOME": str(tmp_path)})
    title = re.search(r'Window\.open\(w, h, "([^"]+)"', (REPO / "blood" / "window.blood").read_text())[1]
    name = title.lower().replace(" ", "-")
    entry = (tmp_path / "applications" / f"{name}.desktop").read_text()
    assert "StartupWMClass=VHI.x86_64\n" in entry


@pytest.mark.skipif(sys.platform == "linux", reason="nothing closes a window there from outside")
def test_closing_the_window_ends_the_program(launch):
    proc = launch()
    time.sleep(2.0)
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/PID", str(proc.pid)], check=True)
    else:
        window_of(proc, "closed")
    assert proc.wait(timeout=5) == 0, proc.log.read_text()[-2000:]
