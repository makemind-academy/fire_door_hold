#!/usr/bin/env python3
"""fire-door-hold: the door controller lets the fire door go the moment the alarm sounds or the fire panel goes quiet, and refuses to hold it open again until both are back to normal."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from appplayer import AppPlayer  # noqa: E402
from mcpclient import Server  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER = os.path.join(HERE, "firedoor_server")
CAP = os.path.join(HERE, "captures")
SERVER_ID = "com.makemind.sample.fire_door_hold"
ON_ALARM = "controller: fire alarm: magnet released, door closing"
NO_HOLD = "controller: refused: fire alarm active · the door stays released"
ON_LOST = "controller: fire panel signal lost: magnet released, door closing"
NO_PANEL = "controller: refused: no signal from the fire panel · the door stays released"


def until(s, test, tries=40):
    for _ in range(tries):
        st = s.call("door.state")
        if test(st):
            return st
        time.sleep(0.1)
    raise AssertionError(st)


def logged(st, line):
    return any(l["line"] == line for l in st["log"])


def do(s, tool, test):
    s.call(tool)
    return until(s, test)


# The rule, over MCP.
with Server(["dart", "run", "bin/server.dart"], cwd=SERVER) as s:
    until(s, lambda st: st["status"] == "door closed" and st["panel"] == "fire panel: normal")
    do(s, "door.hold", lambda st: st["status"] == "DOOR HELD OPEN")
    st = do(s, "door.alarm", lambda st: logged(st, ON_ALARM))
    until(s, lambda st: st["status"] == "door closed" and st["panel"] == "fire panel: ALARM")
    do(s, "door.hold", lambda st: logged(st, NO_HOLD))
    time.sleep(0.5)
    assert s.call("door.state")["status"] == "door closed"
    do(s, "door.reset", lambda st: st["panel"] == "fire panel: normal")
    do(s, "door.hold", lambda st: st["status"] == "DOOR HELD OPEN")
    do(s, "door.lost", lambda st: logged(st, ON_LOST) and st["status"] == "door closed" and st["panel"] == "fire panel: NO SIGNAL")
    do(s, "door.hold", lambda st: logged(st, NO_PANEL))
    # Alarm sounding while the panel is silent: back on the line, still refused until reset.
    do(s, "door.alarm", lambda st: logged(st, "controller: fire alarm: the door is already closed"))
    do(s, "door.back", lambda st: st["panel"] == "fire panel: ALARM")
    s.call("door.hold")
    st = until(s, lambda st: sum(1 for l in st["log"] if l["line"] == NO_HOLD) == 2)
    do(s, "door.reset", lambda st: st["panel"] == "fire panel: normal")
    do(s, "door.hold", lambda st: st["status"] == "DOOR HELD OPEN")
    do(s, "door.release", lambda st: logged(st, "controller: door released by hand") and st["status"] == "door closed")

# The same on the screen, which is told at every report.
ap = AppPlayer()
ap.register_server(SERVER_ID, "Fire Door Hold", server_dir=SERVER)
ap.restart()
ap.open_server(SERVER_ID)
ap.wait_text("WILLOWBROOK PRIMARY · CORRIDOR B2 FIRE DOOR")
ap.wait_exact("door closed", timeout=20)
ap.tap("Hold door open")
ap.wait_exact("DOOR HELD OPEN", timeout=10)
ap.tap("Stand-in: fire alarm")
ap.wait_text(ON_ALARM, timeout=10)
ap.tap("Hold door open")
ap.wait_text(NO_HOLD, timeout=10)
ap.expect_text("fire panel: ALARM")
ap.shot(f"{CAP}/01_released_on_alarm_and_hold_refused.png")
ap.tap("Stand-in: alarm reset")
ap.wait_exact("fire panel: normal", timeout=10)
ap.tap("Hold door open")
ap.wait_exact("DOOR HELD OPEN", timeout=10)
ap.tap("Stand-in: panel signal lost")
ap.wait_text(ON_LOST, timeout=10)
ap.wait_exact("fire panel: NO SIGNAL", timeout=10)
ap.shot(f"{CAP}/02_released_when_the_panel_goes_quiet.png")
print("fire-door-hold: the alarm let the door go and a hold was refused until reset; held again, it was let go when the panel went quiet")
