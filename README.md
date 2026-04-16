# MHN Walker

GPS location simulator for iOS 17+ devices using pymobiledevice3.
Provides a web-based map UI with three movement modes for Monster Hunter Now.

> **Disclaimer:** This tool is for personal and educational use on your own device.
> Use at your own risk. GPS simulation may violate the terms of service of
> location-based games. The authors are not responsible for any consequences.

## Requirements

- macOS
- Python 3.11+
- iPhone with iOS 17+ connected via USB
- Developer mode enabled on the iPhone

## Install

```bash
pip install -e ".[dev]"
```

## Usage

```bash
python -m mhn_walker
```

Open http://127.0.0.1:8080 in your browser.

1. Enter your sudo password and click **Connect** (required for the lockdown tunnel).
2. Choose a mode: **Teleport**, **Walk**, or **Joystick**.
3. Interact with the map.

### Modes

- **Teleport** — Click the map to instantly set your location.
- **Walk** — Click to add waypoints, toggle snap-to-road, pick speed (walk/run/bike), press Start.
- **Joystick** — Drag the virtual joystick or use arrow keys / WASD. Space cycles speed.

### Keyboard Shortcuts (Joystick Mode)

| Key | Action |
|---|---|
| Arrow keys / WASD | Move |
| Space | Cycle walk → run → bike |

## Known Limitations

- Only GPS is simulated. Step counter, barometer, and other sensors are unaffected.
- OSRM public demo server may rate-limit under heavy use.
- pymobiledevice3 DVT sessions can be unstable on some iOS versions (see issue #572).

## Development

```bash
pytest                    # run all tests
pytest tests/unit/        # unit only
pytest tests/integration/ # integration only
coverage run -m pytest && coverage report
```

## License

MIT
