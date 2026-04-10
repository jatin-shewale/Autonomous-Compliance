"""
task_manager.py

Thread-safe singleton for tracking long-running background tasks triggered from
the FastAPI dashboard. Only one task can run at a time. Captures stdout/stderr
into an in-memory ring buffer so the UI can display live logs.
"""

from __future__ import annotations

import io
import sys
import threading
import traceback
from collections import deque
from datetime import datetime
from typing import Callable, Optional


# Maximum number of log lines kept in memory per task
_MAX_LOG_LINES = 500


class _StreamCapture(io.TextIOBase):
    """A file-like object that forks writes to the real stdout AND a callback."""

    def __init__(self, real_stream, sink: Callable[[str], None]):
        self._real = real_stream
        self._sink = sink
        self._buffer = ""

    def write(self, text: str) -> int:
        # Write to the real terminal first
        try:
            self._real.write(text)
            self._real.flush()
        except Exception:
            pass

        # Then fork to the sink, line by line
        self._buffer += text
        while "\n" in self._buffer:
            line, self._buffer = self._buffer.split("\n", 1)
            if line:
                self._sink(line)
        return len(text)

    def flush(self) -> None:
        if self._buffer:
            self._sink(self._buffer)
            self._buffer = ""
        try:
            self._real.flush()
        except Exception:
            pass


class TaskManager:
    """Tracks the state of the single currently-running task."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._status: str = "idle"  # idle | running | completed | failed
        self._task_name: str = ""
        self._started_at: Optional[str] = None
        self._finished_at: Optional[str] = None
        self._log_buffer: deque[str] = deque(maxlen=_MAX_LOG_LINES)
        self._result: str = ""
        self._thread: Optional[threading.Thread] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def is_running(self) -> bool:
        with self._lock:
            return self._status == "running"

    def get_status(self) -> dict:
        """Return a snapshot of the current task state."""
        with self._lock:
            return {
                "status": self._status,
                "task_name": self._task_name,
                "started_at": self._started_at,
                "finished_at": self._finished_at,
                "log": list(self._log_buffer),
                "result": self._result,
            }

    def start(self, task_name: str, fn: Callable[[], str]) -> dict:
        """Start *fn* in a background thread. Returns immediately.

        Returns a dict with `ok` and `message`. If another task is already
        running, the request is rejected.
        """
        with self._lock:
            if self._status == "running":
                return {
                    "ok": False,
                    "message": f"Another task is already running: {self._task_name}",
                }

            # Reset state for the new run
            self._status = "running"
            self._task_name = task_name
            self._started_at = datetime.now().isoformat(timespec="seconds")
            self._finished_at = None
            self._log_buffer.clear()
            self._result = ""

        self._append_log(f"[TaskManager] Starting: {task_name}")

        def _runner() -> None:
            # Capture stdout + stderr so the UI can tail them
            old_stdout = sys.stdout
            old_stderr = sys.stderr
            sys.stdout = _StreamCapture(old_stdout, self._append_log)
            sys.stderr = _StreamCapture(old_stderr, self._append_log)
            try:
                result_msg = fn() or "Task completed successfully."
                with self._lock:
                    self._status = "completed"
                    self._result = result_msg
                self._append_log(f"[TaskManager] DONE: {result_msg}")
            except Exception as exc:
                tb = traceback.format_exc()
                with self._lock:
                    self._status = "failed"
                    self._result = f"{type(exc).__name__}: {exc}"
                self._append_log(f"[TaskManager] FAILED: {exc}")
                self._append_log(tb)
            finally:
                sys.stdout = old_stdout
                sys.stderr = old_stderr
                with self._lock:
                    self._finished_at = datetime.now().isoformat(timespec="seconds")

        self._thread = threading.Thread(
            target=_runner, name=f"task-{task_name}", daemon=True
        )
        self._thread.start()

        return {"ok": True, "message": f"Started: {task_name}"}

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _append_log(self, line: str) -> None:
        with self._lock:
            # Strip trailing whitespace and ANSI color codes (basic cleanup)
            clean = line.rstrip()
            if clean:
                self._log_buffer.append(clean)


# Module-level singleton
task_manager = TaskManager()
