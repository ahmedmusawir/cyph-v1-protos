"""The run directory shared by the worker, the simulator and the suite:
the simulator's socket, the simulated clock (E-21) and the one transport target.
Nothing here reads the wall clock."""
import os
import tempfile

T0 = 1767603600   # 2026-01-05T09:00:00Z, the simulated start of every campaign


def new_run_dir():
    """A short private directory for the socket (a socket path is limited to about 100 characters)."""
    base = os.environ.get("XDG_RUNTIME_DIR")
    d = tempfile.mkdtemp(prefix="pem-", dir=base if base and os.path.isdir(base) else None)
    if len(os.path.join(d, "sim.sock")) > 100:
        raise SystemExit("run directory path too long for a socket: " + d)
    return d


def now(run_dir):
    with open(os.path.join(run_dir, "clock")) as fh:
        return int(fh.read().strip())


def set_clock(run_dir, t):
    tmp = os.path.join(run_dir, "clock.tmp")
    with open(tmp, "w") as fh:
        fh.write("%d\n" % t)
    os.replace(tmp, os.path.join(run_dir, "clock"))


def target(run_dir):
    with open(os.path.join(run_dir, "transport.target")) as fh:
        return fh.read().strip()
