# Manual Smoke Tests

Run these with a real iPhone connected before each release.

## Setup

1. iPhone with iOS 17+ connected via USB
2. Developer mode enabled
3. `python -m mhn_walker` running
4. Browser open at http://127.0.0.1:8080

## Checklist

- [ ] **Connect** — Enter sudo password, click Connect. Status chips turn green.
- [ ] **Teleport** — Click a location (e.g., Taipei 101: 25.0340, 121.5645). Open Apple Maps on iPhone — pin should appear at that location.
- [ ] **Walk (polyline)** — Add 3+ waypoints forming a ~500m path. Uncheck snap-to-road. Start. Marker moves along the path. iPhone Maps updates.
- [ ] **Walk (snap-to-road)** — Same path but check snap-to-road. Confirm route follows real roads (polyline count higher than waypoint count).
- [ ] **Walk pause/resume** — During walk, click Pause. Marker stops. Click Resume. Marker continues.
- [ ] **Walk stop** — Click Stop mid-walk. Marker stops. Controls reset.
- [ ] **Joystick** — Switch to Joystick, Start. Press W/arrow-up. Marker moves north. Press Space to cycle speed — marker moves faster.
- [ ] **Joystick drag** — Drag the virtual joystick pad. Marker follows heading.
- [ ] **Unplug/replug** — Unplug USB. Status chips turn red. Plug back in. Status recovers (no new sudo prompt needed).
- [ ] **Tunnel kill** — In another terminal: `sudo kill $(pgrep -f 'lockdown start-tunnel')`. Chip turns red/amber. App auto-restarts tunnel. Chip returns to green.
- [ ] **Save favorite location** — After teleporting, verify the location can be saved to favorites and recalled.
- [ ] **Save favorite route** — After defining waypoints, save as favorite. Reload page. Click the saved route — waypoints load.
- [ ] **Delete favorite** — Click X on a favorite. Verify it's removed.
