"""Agent workspace filesystem and shell execution helpers."""

from __future__ import annotations

import re
import shlex
import subprocess
from pathlib import Path
from typing import Any


MAX_BASH_OUTPUT_BYTES = 20 * 1024


class WorkspaceError(Exception):
    """Workspace operation failure with a stable tool error type."""

    def __init__(self, error_type: str, message: str) -> None:
        """Create a workspace error safe to expose in tool results."""
        super().__init__(message)
        self.error_type = error_type
        self.message = message


class Workspace:
    """Filesystem sandbox for one agent's local text workspace."""

    def __init__(self, data_dir: Path, agent_id: str) -> None:
        """Create a workspace rooted at ``data/workspaces/{agent_id}``."""
        self.agent_id = agent_id
        root = data_dir / "workspaces" / agent_id
        root.mkdir(parents=True, exist_ok=True)
        self.root = root.resolve()

    def resolve(self, path: str) -> Path:
        """Resolve a relative workspace path and reject boundary escapes."""
        if not path:
            raise WorkspaceError("invalid_path", "path must not be empty")

        requested = Path(path)
        if requested.is_absolute():
            raise WorkspaceError("workspace_escape", "absolute paths are not allowed")

        resolved = (self.root / requested).resolve()
        # Path.resolve() follows symlinks; relative_to() then rejects ../ and
        # symlink targets that leave the agent workspace.
        try:
            resolved.relative_to(self.root)
        except ValueError as exc:
            raise WorkspaceError("workspace_escape", "path escapes the agent workspace") from exc
        return resolved

    def read_text(self, path: str, max_bytes: int = 65536) -> str:
        """Read a UTF-8 text file inside this workspace."""
        resolved = self.resolve(path)
        if not resolved.exists():
            raise WorkspaceError("file_not_found", "file does not exist")
        if not resolved.is_file():
            raise WorkspaceError("not_file", "path is not a file")
        if resolved.stat().st_size > max_bytes:
            raise WorkspaceError("file_too_large", f"file exceeds {max_bytes} bytes")
        try:
            return resolved.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise WorkspaceError("invalid_utf8", "file is not valid UTF-8 text") from exc

    def write_text(self, path: str, content: str, max_bytes: int = 262144) -> None:
        """Write UTF-8 text to a file inside this workspace."""
        if not isinstance(content, str):
            raise WorkspaceError("invalid_arguments", "content must be a string")
        encoded = content.encode("utf-8")
        if len(encoded) > max_bytes:
            raise WorkspaceError("file_too_large", f"content exceeds {max_bytes} bytes")

        resolved = self.resolve(path)
        parent = resolved.parent.resolve()
        # Parent is checked separately before mkdir/write so a symlinked
        # directory cannot redirect new files outside the workspace.
        try:
            parent.relative_to(self.root)
        except ValueError as exc:
            raise WorkspaceError("workspace_escape", "path escapes the agent workspace") from exc
        parent.mkdir(parents=True, exist_ok=True)
        resolved.write_text(content, encoding="utf-8")

    def run_bash(
        self,
        command: str,
        timeout_seconds: int = 30,
        *,
        network_allowed: bool = True,
    ) -> dict[str, Any]:
        """Run a bounded bash command from the workspace root."""
        self.validate_bash_command(command, network_allowed=network_allowed)

        try:
            completed = subprocess.run(
                command,
                cwd=self.root,
                shell=True,
                executable="/bin/bash",
                capture_output=True,
                text=True,
                errors="replace",
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            return {
                "returncode": None,
                "stdout": self._truncate(exc.stdout or ""),
                "stderr": self._truncate(exc.stderr or ""),
                "timed_out": True,
            }

        return {
            "returncode": completed.returncode,
            "stdout": self._truncate(completed.stdout),
            "stderr": self._truncate(completed.stderr),
            "timed_out": False,
        }

    def validate_bash_command(self, command: str, *, network_allowed: bool) -> None:
        """Validate shell command text before execution."""
        if not isinstance(command, str) or not command.strip():
            raise WorkspaceError("invalid_arguments", "command must be a non-empty string")
        self._reject_workspace_escape_command(command)
        if self._looks_like_background_command(command):
            raise WorkspaceError("background_command", "background or long-running commands are not allowed")
        if not network_allowed:
            self._reject_network_command(command)

    @staticmethod
    def _truncate(value: str) -> str:
        """Return output truncated to the MVP 20KB tool-result limit."""
        data = value.encode("utf-8")
        if len(data) <= MAX_BASH_OUTPUT_BYTES:
            return value
        truncated = data[:MAX_BASH_OUTPUT_BYTES].decode("utf-8", errors="ignore")
        return truncated + "\n[truncated]"

    @staticmethod
    def _looks_like_background_command(command: str) -> bool:
        """Detect obvious background or daemon-style shell commands."""
        stripped = command.strip()
        patterns = [
            r"(^|\s)nohup\s+",
            r"(^|\s)disown(\s|$)",
            r"(^|\s)setsid\s+",
            r"(^|\s)tail\s+-f(\s|$)",
            r"(^|\s)while\s+true\b",
            r"(^|\s)sleep\s+inf(inity)?\b",
            r"(?<!&)&(?!&)",
        ]
        return any(re.search(pattern, stripped) for pattern in patterns)

    def _reject_workspace_escape_command(self, command: str) -> None:
        """Reject obvious shell references outside the workspace."""
        tokens = Workspace._shell_tokens(command)
        sensitive_roots = (
            "/bin",
            "/boot",
            "/dev",
            "/etc",
            "/home",
            "/mnt",
            "/opt",
            "/proc",
            "/root",
            "/run",
            "/sbin",
            "/sys",
            "/tmp",
            "/usr",
            "/var",
        )
        # This is command-level conservative screening, not a production shell
        # sandbox. It rejects the obvious escape forms cwd alone cannot stop.
        if "../" in command or command == ".." or re.search(r"(^|[\s;&|])cd\s+\.\.($|[\s;&|])", command):
            raise WorkspaceError("workspace_escape", "bash command references a parent directory")
        if re.search(r"(^|[\s;&|])cd\s+/($|[\s;&|])", command):
            raise WorkspaceError("workspace_escape", "bash command changes to filesystem root")
        for token in tokens:
            if token == ".." or token.startswith("../") or "/../" in token:
                raise WorkspaceError("workspace_escape", "bash command references a parent directory")
            if token.startswith(sensitive_roots):
                raise WorkspaceError("workspace_escape", "bash command references an absolute path outside the workspace")
            self._reject_escaping_path_token(token)

    def _reject_escaping_path_token(self, token: str) -> None:
        """Reject existing relative path tokens that resolve outside root."""
        if self._skip_path_token(token):
            return
        candidate = (self.root / token).resolve()
        if not candidate.exists():
            return
        # Conservative token-level check: this is not full shell parsing, but it
        # catches existing path arguments and symlinks that cwd cannot confine.
        try:
            candidate.relative_to(self.root)
        except ValueError as exc:
            raise WorkspaceError("workspace_escape", "bash command path escapes the agent workspace") from exc

    @staticmethod
    def _skip_path_token(token: str) -> bool:
        """Return whether a shell token is unlikely to be a path argument."""
        if not token or token in {"&&", "||", "|", ";", ">", ">>", "<", "2>", "2>>"}:
            return True
        if token.startswith("-") or "=" in token:
            return True
        return Path(token).is_absolute()

    @staticmethod
    def _reject_network_command(command: str) -> None:
        """Reject common download, install, and VCS network commands."""
        tokens = Workspace._shell_tokens(command)
        normalized = " ".join(tokens)
        # MVP only provides command-level conservative blocking when network is
        # disabled; it does not claim complete network sandbox isolation.
        network_patterns = [
            r"(^|\s)curl(\s|$)",
            r"(^|\s)wget(\s|$)",
            r"(^|\s)git\s+(clone|fetch|pull)(\s|$)",
            r"(^|\s)pip[0-9.]*\s+install(\s|$)",
            r"(^|\s)python[0-9.]*\s+-m\s+pip\s+install(\s|$)",
            r"(^|\s)uv\s+add(\s|$)",
            r"(^|\s)npm\s+(install|i|add)(\s|$)",
            r"(^|\s)pnpm\s+(install|i|add)(\s|$)",
            r"(^|\s)yarn\s+(add|install)(\s|$)",
        ]
        if any(re.search(pattern, normalized) for pattern in network_patterns):
            raise WorkspaceError("network_disabled", "bash network, install, and download commands are disabled")

    @staticmethod
    def _shell_tokens(command: str) -> list[str]:
        """Best-effort shell tokenization for conservative command screening."""
        try:
            return shlex.split(command, posix=True)
        except ValueError:
            # If shell parsing fails, fall back to whitespace tokens so the
            # caller still gets conservative checks before bash execution.
            return command.split()
