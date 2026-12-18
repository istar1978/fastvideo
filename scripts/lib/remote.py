"""SSH transport abstraction for av-studio.

Uses the system ssh/scp CLI. BatchMode only — NEVER prompts for a password,
NEVER stores credentials. If key auth is unavailable, callers get a clear
"credentials required" result and stop; they must not claim deploy succeeded.
"""
from __future__ import annotations

import shlex
import socket
from pathlib import Path

from .common import which, run


class Remote:
    def __init__(self, host: str, port: int = 22, user: str | None = None,
                 key_path: str | None = None, timeout: int = 12):
        self.host = host
        self.port = port
        self.user = user
        self.key_path = key_path
        self.timeout = timeout

    @property
    def target(self) -> str:
        return f"{self.user}@{self.host}" if self.user else self.host

    def _ssh_opts(self) -> list[str]:
        opts = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
                "-o", "StrictHostKeyChecking=accept-new", "-p", str(self.port)]
        if self.key_path:
            opts += ["-i", str(self.key_path), "-o", "IdentitiesOnly=yes"]
        return opts

    def tcp_open(self, timeout: float = 2.0) -> bool:
        try:
            with socket.create_connection((self.host, self.port), timeout=timeout):
                return True
        except OSError:
            return False

    def auth_ok(self) -> tuple[bool, str]:
        if not self.user:
            return False, "no SSH user supplied"
        if not self.tcp_open():
            return False, f"{self.host}:{self.port} unreachable"
        r = self.run("printf __AV_OK__", timeout=self.timeout)
        if r["ok"] and "__AV_OK__" in r["out"]:
            return True, "ok"
        return False, f"SSH auth failed for {self.target}: {r['err'][:200] or 'no usable key'}"

    def run(self, command: str, *, timeout: int | None = None) -> dict:
        cmd = self._ssh_opts() + [self.target, command]
        return run(cmd, timeout=timeout or self.timeout)

    def scp_put(self, local: Path | str, remote_path: str) -> dict:
        if not which("scp"):
            return {"ok": False, "rc": 127, "out": "", "err": "scp not installed"}
        cmd = ["scp", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
               "-o", "StrictHostKeyChecking=accept-new", "-P", str(self.port)]
        if self.key_path:
            cmd += ["-i", str(self.key_path)]
        cmd += [str(local), f"{self.target}:{remote_path}"]
        return run(cmd, timeout=60)

    def scp_get(self, remote_path: str, local: Path | str) -> dict:
        if not which("scp"):
            return {"ok": False, "rc": 127, "out": "", "err": "scp not installed"}
        cmd = ["scp", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5",
               "-o", "StrictHostKeyChecking=accept-new", "-P", str(self.port)]
        if self.key_path:
            cmd += ["-i", str(self.key_path)]
        cmd += [f"{self.target}:{remote_path}", str(local)]
        return run(cmd, timeout=60)

    def probe_env(self) -> dict:
        """Read-only remote environment snapshot."""
        script = (
            "echo OS=$(uname -s); echo ARCH=$(uname -m); "
            "command -v tela >/dev/null && echo TELA=yes || echo TELA=no; "
            "command -v ffmpeg >/dev/null && echo FFMPEG=yes || echo FFMPEG=no; "
            "command -v claude >/dev/null && echo CLAUDE=yes || echo CLAUDE=no; "
            "test -d ~/.claude/skills && echo SKILLS=yes || echo SKILLS=no; "
            "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits 2>/dev/null | head -1 || true"
        )
        r = self.run(script, timeout=self.timeout)
        out: dict = {"reachable": self.tcp_open(), "auth": False, "raw": r["out"], "err": r["err"][:200]}
        if r["ok"]:
            out["auth"] = True
            for line in r["out"].splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    out[k.lower()] = v
            if r["out"].strip():
                out["gpu_line"] = r["out"].strip().splitlines()[-1]
        return out
