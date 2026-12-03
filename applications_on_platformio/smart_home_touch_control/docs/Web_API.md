# Web API - Smart Home Touch and Web Control

**© 2026 [Pro_Amine LLC](https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir and Abdel Azim Anwar**

The page in `data/` uses three requests. Anything else that can send HTTP on the same network can use them too: a script, a phone shortcut, another board.

The board owns the state. A request changes the relay first and then returns the new state, so the answer is always what the hardware is doing.

## `GET /api/state`

Returns the complete state. The page calls it once per second.

```json
{
  "version": "1.0.0",
  "uptime": 125,
  "network": { "mode": "access-point", "ip": "192.168.4.1" },
  "devices": [
    { "id": "oven", "on": true, "source": "web", "onSeconds": 42, "autoOffMinutes": 60,
      "remainingSeconds": 3558, "pad": "ready", "padValue": 40, "padRest": 41 },
    { "id": "lamp", "on": false, "source": "touch", "onSeconds": 0, "autoOffMinutes": 0,
      "remainingSeconds": 0, "pad": "ready", "padValue": 37, "padRest": 38 }
  ]
}
```

| Field | Meaning |
|---|---|
| `version` | Firmware version |
| `uptime` | Seconds since the board started |
| `network.mode` | `access-point` (the board's own network) or `station` (joined a router) |
| `network.ip` | Address of the board in that mode |
| `devices[].id` | `oven`, `lamp`, `tv` or `ac` |
| `devices[].on` | Relay state |
| `devices[].source` | Who changed it last: `touch`, `web`, `timer` (safety timer) or `none` (unchanged since start) |
| `devices[].onSeconds` | How long it has been on; 0 when off |
| `devices[].autoOffMinutes` | Maximum on-time; 0 means no limit. 60 for the oven |
| `devices[].remainingSeconds` | Time left before the safety timer switches it off; 0 when off or unlimited |
| `devices[].pad` | `ready`, `touched`, or `disabled` when calibration found the pad unusable |
| `devices[].padValue`, `padRest` | Latest touch reading and the resting value it is compared with; useful when tuning a pad |

## `POST /api/device`

Switches one load. Parameters are sent as a form body (`application/x-www-form-urlencoded`).

| Parameter | Values |
|---|---|
| `id` | `oven`, `lamp`, `tv`, `ac` |
| `state` | `on`, `off`, `toggle` |

```bash
curl -X POST -d "id=lamp&state=on" http://192.168.4.1/api/device
```

Answer: the same JSON as `GET /api/state`. A wrong `id` or `state` gives HTTP 400 with `{"error": "..."}` and changes nothing.

## `POST /api/all-off`

Switches every load off and returns the state.

```bash
curl -X POST http://192.168.4.1/api/all-off
```

## Files

Every other path is looked up in LittleFS: `/` is `index.html`, and `style.css` and `app.js` are served with their content types. A path that contains `..` is refused. When the files were not uploaded, `/` answers with a short page that tells the reader to run `pio run --target uploadfs`.

## Limits

- There is no login. Everyone who can join the network can switch the loads, so the Wi-Fi password is the only lock. Do not forward the port to the internet.
- The server handles one request at a time. That is enough for a few open pages; it is not a public service.
- State changes are GET-safe: only `POST` requests switch a relay, so a link, a preview or a page reload can never do it.

## Trying the page without a board

```bash
python test/mock_board.py
```

then open `http://localhost:8080`. The mock answers the same three requests, and `curl -X POST -d "id=lamp" http://localhost:8080/mock/touch` imitates a touch.
