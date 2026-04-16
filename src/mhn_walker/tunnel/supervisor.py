import asyncio
import logging
import subprocess
import sys
from enum import Enum
from typing import Callable

logger = logging.getLogger(__name__)

class TunnelState(Enum):
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    RESTARTING = "restarting"
    FAILED = "failed"

class TunnelSupervisor:
    def __init__(self, health_interval: float = 5.0, max_retries: int = 1, spawn_fn: Callable | None = None):
        self._health_interval = health_interval
        self._max_retries = max_retries
        self._spawn_fn = spawn_fn or self._default_spawn
        self._process = None
        self._state = TunnelState.STOPPED
        self._tunnel_info: dict | None = None
        self._health_task: asyncio.Task | None = None
        self._on_state_change: Callable | None = None

    @property
    def state(self) -> TunnelState:
        return self._state

    @property
    def tunnel_info(self) -> dict | None:
        return self._tunnel_info

    def on_state_change(self, callback: Callable) -> None:
        self._on_state_change = callback

    async def start(self, password: str) -> dict:
        self._state = TunnelState.STARTING
        self._tunnel_info, self._process = await self._spawn_fn(password)
        self._state = TunnelState.RUNNING
        self._health_task = asyncio.create_task(self._health_loop(password))
        await self._notify(self._state)
        return self._tunnel_info

    async def stop(self) -> None:
        self._state = TunnelState.STOPPED
        if self._health_task:
            self._health_task.cancel()
            try:
                await self._health_task
            except asyncio.CancelledError:
                pass
            self._health_task = None
        if self._process:
            self._process.terminate()
            self._process = None
        self._tunnel_info = None
        await self._notify(self._state)

    async def _health_loop(self, password: str) -> None:
        failures = 0
        try:
            while self._state == TunnelState.RUNNING:
                await asyncio.sleep(self._health_interval)
                if self._state != TunnelState.RUNNING:
                    break
                if self._is_alive():
                    failures = 0
                else:
                    failures += 1
                    logger.warning("Tunnel health check failed (%d)", failures)
                    if self._max_retries == 0:
                        self._state = TunnelState.FAILED
                        await self._notify(self._state)
                        break
                    if failures >= 2:
                        if await self._try_restart(password):
                            failures = 0
                        else:
                            self._state = TunnelState.FAILED
                            await self._notify(self._state)
                            break
        except asyncio.CancelledError:
            pass

    def _is_alive(self) -> bool:
        return self._process is not None and self._process.returncode is None

    async def _try_restart(self, password: str) -> bool:
        for attempt in range(self._max_retries + 1):
            try:
                self._state = TunnelState.RESTARTING
                await self._notify(self._state)
                if self._process:
                    self._process.terminate()
                self._tunnel_info, self._process = await self._spawn_fn(password)
                self._state = TunnelState.RUNNING
                await self._notify(self._state)
                return True
            except Exception:
                logger.exception("Restart attempt %d failed", attempt)
        return False

    async def _notify(self, state: TunnelState) -> None:
        if self._on_state_change:
            result = self._on_state_change(state)
            if asyncio.iscoroutine(result):
                await result

    @staticmethod
    def _parse_tunnel_line(line: str) -> dict:
        parts = line.strip().split()
        if len(parts) != 2:
            raise RuntimeError(f"Unexpected tunnel output: {line!r}")
        host, port = parts
        return {"host": host, "port": int(port)}

    @staticmethod
    async def _default_spawn(password: str) -> tuple[dict, subprocess.Popen]:
        proc = subprocess.Popen(
            [
                "sudo", "-S",
                sys.executable, "-m", "pymobiledevice3",
                "lockdown", "start-tunnel", "--script-mode",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        proc.stdin.write(password.encode() + b"\n")
        proc.stdin.flush()
        line = await asyncio.get_event_loop().run_in_executor(None, proc.stdout.readline)
        info = TunnelSupervisor._parse_tunnel_line(line.decode())
        return info, proc
