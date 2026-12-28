import os, json, re, subprocess, shutil, time, tempfile
from pathlib import Path

hub = Path.home() / ".corvus/status/skua.json"


def status(task, step, progress=None, eta=None):
    hub.parent.mkdir(parents=True, exist_ok=True)
    d = dict(agent="Skua", task=task, step=step)
    if progress is not None:
        d["progress"] = progress
    if eta:
        d["eta"] = eta
    with tempfile.NamedTemporaryFile("w", dir=hub.parent, delete=False) as f:
        json.dump(d, f)
    os.replace(f.name, hub)


def cmd(*args):
    return subprocess.check_output(args, timeout=1, text=True)


def read():
    def get(f):
        try:
            return f()
        except Exception:
            return None

    def battery():
        b = cmd("pmset", "-g", "batt")
        return (
            "AC Power" in b if " Power" in b else None,
            int(re.search(r"(\d+)%", b)[1]),
        )

    ac, charge = get(battery) or (None, None)

    def temp():
        raw = int(
            re.search(
                r'"Temperature" = (\d+)', cmd("ioreg", "-rn", "AppleSmartBattery")
            )[1]
        )
        return round(raw / 10 - 273.15, 2)

    return dict(
        time=time.time(),
        heat=get(
            lambda: ["nominal", "fair", "serious", "critical"][int(cmd(str(THERMAL)))]
        ),
        temp=get(temp),
        mem=get(
            lambda: int(
                re.search(r"free percentage: (\d+)%", cmd("memory_pressure"))[1]
            )
        ),
        swap=get(
            lambda: float(
                re.search(r"used = ([\d.]+)M", cmd("sysctl", "vm.swapusage"))[1]
            )
            * 2**20
            / 1e9
        ),
        disk=get(lambda: shutil.disk_usage(Path.home()).free / 1e9),
        ac=ac,
        charge=charge,
    )


def level(x, initial):
    h, t, m, s, d, a, c = [
        x[k] for k in ("heat", "temp", "mem", "swap", "disk", "ac", "charge")
    ]
    delta = s - initial if None not in (s, initial) else 0
    if (
        a is not True
        or (c is not None and c < 20)
        or h == "critical"
        or (t != None and t > 42)
        or (m != None and m < 10)
        or delta >= 3
        or (d != None and d < 5)
    ):
        return "stop"
    if (
        None in (*x.values(), initial)
        or c < 25
        or h == "serious"
        or t >= 38
        or m < 20
        or delta >= 1
        or d < 8
    ):
        return "slow"
    return "normal" if m >= 25 and d >= 10 else "hold"


THERMAL = Path(__file__).resolve().parents[1] / "_build" / "thermal"


def prepare():
    source = Path(__file__).with_name("thermal.swift")
    if not THERMAL.exists() or THERMAL.stat().st_mtime < source.stat().st_mtime:
        THERMAL.parent.mkdir(exist_ok=True)
        subprocess.run(["swiftc", source, "-o", THERMAL], check=True)


class Control:
    """Time is monotonic. A pause requires 15 consecutive normal minutes."""

    def __init__(self, cap=5):
        self.cap = min(5, max(1, cap))
        self.jobs = min(3, self.cap)
        self.window = []
        self.charge_window = []
        self.stable = None
        self.since = None
        self.delay = 300

    def update(self, x, now):
        # Use the low-water mark over ten minutes. Keep one preceding
        # sample because polling jitter can straddle the left boundary.
        swap = x["swap"]
        while len(self.window) > 1 and self.window[1][0] <= now - 600:
            self.window.pop(0)
        grew = self.window and swap is not None and swap > self.window[-1][1]
        if swap is not None:
            self.window.append((now, swap))
        base = min((v for _, v in self.window), default=None)
        state = level(x, base)
        # A weak supply may report AC and charging while the battery drains.
        charge = x["charge"]
        history = self.charge_window
        while history and history[0][0] < now - 600:
            history.pop(0)
        falling = False
        if charge is not None:
            falling = bool(history and charge < history[-1][1])
            history.append((now, charge))
            loss = max(v for _, v in history) - charge
            if loss >= 2:
                state = "stop"
            elif loss and state != "stop":
                state = "slow"
        if level(x, swap) != "normal":
            self.stable = None
        elif grew or falling or self.stable is None:
            self.stable = now
        if not self.jobs:
            if (
                state == "normal"
                and self.stable is not None
                and now - self.stable >= 900
            ):
                self.window = [(now, swap)]
                self.jobs = min(self.cap, 2)
                self.delay = 300
                self.since = now
            return state, self.jobs
        if state != "normal":
            self.since = None
        elif self.since is None:
            self.since = now
        if state == "stop":
            self.jobs = 0
            self.delay = 900
        elif state == "slow" and self.jobs:
            self.jobs = max(1, self.jobs - 2)
            self.delay = 600
        elif self.since is not None and now - self.since >= self.delay:
            self.jobs = min(self.cap, 2 if not self.jobs else self.jobs + 1)
            self.since = now
            self.delay = 300
        return state, self.jobs


def watch(path):
    prepare()
    control = Control()
    deadline = time.monotonic()
    while True:
        x = read()
        state, jobs = control.update(x, time.monotonic())
        missing = [k for k, v in x.items() if v is None]
        x.update(state=state, jobs=jobs, missing=missing)
        with path.open("a") as f:
            print(json.dumps(x), file=f)
        yield x
        deadline += 10
        time.sleep(max(0, deadline - time.monotonic()))
