"""Run inside a disposable container with an isolated /host-dev."""
import os
from pathlib import Path
import signal
import subprocess
import time

devices = Path("/host-dev")
devices.mkdir()
mav = devices / "pixhawk_mavlink"
dds = devices / "pixhawk_dds"


def connect(path):
    master, slave = os.openpty()
    path.symlink_to(os.ttyname(slave))
    os.close(slave)
    return master


def children():
    result = {}
    for cmd in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args = cmd.read_bytes().split(b"\0")
        except OSError:
            continue
        if args[0] in (b"mavlink-routerd", b"MicroXRCEAgent"):
            result[args[0]] = int(cmd.parent.name)
    return result


def expect(count):
    for _ in range(50):
        current = children()
        if len(current) == count:
            time.sleep(0.6)
            if children() == current:
                return current
        time.sleep(0.1)
    raise AssertionError(children())


with subprocess.Popen(["python3", "-u", "/opt/supervisor.py"]) as supervisor:
    try:
        expect(0)
        first = connect(dds)
        agent = expect(1)[b"MicroXRCEAgent"]
        second = connect(mav)
        router = expect(2)[b"mavlink-routerd"]
        dds.unlink()
        os.close(first)
        assert expect(1) == {b"mavlink-routerd": router}
        first = connect(dds)
        new = expect(2)
        assert new[b"MicroXRCEAgent"] != agent
        assert new[b"mavlink-routerd"] == router
        mav.unlink()
        os.close(second)
        assert expect(1) == {b"MicroXRCEAgent": new[b"MicroXRCEAgent"]}
        second = connect(mav)
        assert expect(2)[b"mavlink-routerd"] != router
        os.kill(new[b"MicroXRCEAgent"], signal.SIGKILL)
        assert expect(2)[b"MicroXRCEAgent"] != new[b"MicroXRCEAgent"]
    finally:
        supervisor.terminate()
        assert supervisor.wait(timeout=6) == 0
    assert not children()
