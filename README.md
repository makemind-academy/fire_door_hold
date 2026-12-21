# fire-door-hold

A fire door propped open lets smoke down the corridor the children are walking out through. A release sent from a screen arrives late, or not at all when the network is down in the fire. So the door controller itself lets the door go the moment the alarm sounds or the fire panel goes quiet. It refuses to hold the door open again until both are back to normal: a silent panel cannot say there is no fire. The screen asks and shows the controller's own answers. It subscribes to `school://fire-door-b2` once and is told at every report.

There is no hardware here: `holder/holder.c` is a C stand-in for the controller, the door magnet and the line from the fire panel. The panel buttons are stand-ins and are labelled as such. The screen says so.

| Step | Controller |
|---|---|
| Hold door open | held on its magnet |
| fire alarm | magnet released, door closing |
| Hold door open | refused: fire alarm active |
| alarm reset, Hold door open | held |
| panel signal lost | magnet released, door closing |
| Hold door open | refused: no signal from the fire panel |
| alarm while silent, then signal back | Hold still refused until the alarm is reset |
| Release door | released by hand |

## What is here

- `holder/` — the C stand-in.
- `firedoor_server/` — Dart MCP server (`mcp_server` from pub.dev) that passes each command to the controller, shows the door, the panel and every answer the controller reports, publishes them as a resource and notifies subscribers, and serves the app's page as a `ui://` resource.
- `fire_door_hold.mbd/` — the app as a folder of JSON. No build step.
- `captures/` — screenshots taken from AppPlayer by `verify.py`.
- `verify.py`, `verify.sh` — the check.

## Open it in AppPlayer

Build the controller (`cc -O2 -o holder holder.c` in `holder/`), then add a server app with command `dart`, arguments `run <absolute path>/firedoor_server/bin/server.dart`. The server finds its own files from where it is, so no working folder is needed.

## Verify

```bash
bash verify.sh
```

Over MCP first, the whole table, then on the screen for the alarm and the silent panel.
