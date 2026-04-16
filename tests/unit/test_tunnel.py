import asyncio
import pytest
from mhn_walker.tunnel.supervisor import TunnelSupervisor, TunnelState


def test_parse_tunnel_line_valid():
    assert TunnelSupervisor._parse_tunnel_line("fd00::1 60000\n") == {
        "host": "fd00::1",
        "port": 60000,
    }


def test_parse_tunnel_line_empty_raises():
    with pytest.raises(RuntimeError, match="tunnel"):
        TunnelSupervisor._parse_tunnel_line("")

class FakeProcess:
    def __init__(self, alive=True):
        self.returncode = None if alive else 1
        self.terminated = False

    def terminate(self):
        self.terminated = True
        self.returncode = -15

async def make_spawn_fn(process: FakeProcess, info: dict):
    async def spawn(password: str):
        return info, process
    return spawn

@pytest.fixture
def tunnel_info():
    return {"host": "fd00::1", "port": 60000}

async def test_start_sets_running(tunnel_info):
    proc = FakeProcess(alive=True)
    spawn = await make_spawn_fn(proc, tunnel_info)
    sup = TunnelSupervisor(health_interval=100.0, max_retries=1, spawn_fn=spawn)
    info = await sup.start("password123")
    assert info == tunnel_info
    assert sup.state == TunnelState.RUNNING
    await sup.stop()

async def test_stop_terminates_process(tunnel_info):
    proc = FakeProcess(alive=True)
    spawn = await make_spawn_fn(proc, tunnel_info)
    sup = TunnelSupervisor(health_interval=100.0, max_retries=1, spawn_fn=spawn)
    await sup.start("password123")
    await sup.stop()
    assert proc.terminated is True
    assert sup.state == TunnelState.STOPPED

async def test_health_check_detects_dead_process(tunnel_info):
    proc = FakeProcess(alive=True)
    spawn = await make_spawn_fn(proc, tunnel_info)
    state_changes = []
    sup = TunnelSupervisor(health_interval=0.05, max_retries=0, spawn_fn=spawn)
    sup.on_state_change(lambda s: state_changes.append(s))
    await sup.start("pw")
    proc.returncode = 1
    await asyncio.sleep(0.3)
    assert TunnelState.FAILED in state_changes
    await sup.stop()

async def test_stop_is_safe_when_not_started():
    sup = TunnelSupervisor()
    await sup.stop()
    assert sup.state == TunnelState.STOPPED
