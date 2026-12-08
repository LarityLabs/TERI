#!/usr/bin/env python3
"""Run the existing TERI trainer and sample this process's Windows working set."""

from __future__ import annotations

import argparse
import ctypes
import json
import sys
import threading
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def memory_reader() -> tuple[Any, str | None]:
    if sys.platform != "win32":
        return None, "GetProcessMemoryInfo sampler requires Windows"
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        get_info = psapi.GetProcessMemoryInfo
        get_info.argtypes = [ctypes.c_void_p, ctypes.POINTER(PROCESS_MEMORY_COUNTERS), ctypes.c_ulong]
        get_info.restype = ctypes.c_int
        process_handle = kernel32.GetCurrentProcess()

        def sample() -> tuple[int, int]:
            counters = PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(counters)
            if not get_info(process_handle, ctypes.byref(counters), counters.cb):
                raise OSError(ctypes.get_last_error(), "GetProcessMemoryInfo failed")
            return int(counters.PeakWorkingSetSize), int(counters.WorkingSetSize)

        sample()
        return sample, None
    except Exception as error:
        return None, f"{type(error).__name__}: {error}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    args = parser.parse_args()
    sample, sampler_error = memory_reader()
    stop = threading.Event()
    state = {"peak": 0, "current": 0, "samples": 0, "error": sampler_error}

    def monitor() -> None:
        if sample is None:
            return
        while not stop.is_set():
            try:
                peak, current = sample()
                state["peak"] = max(state["peak"], peak)
                state["current"] = current
                state["samples"] += 1
            except Exception as error:  # keep training evidence if monitoring fails
                state["error"] = f"{type(error).__name__}: {error}"
                return
            stop.wait(0.05)

    monitor_thread = threading.Thread(target=monitor, name="teri-working-set-sampler", daemon=True)
    monitor_thread.start()
    try:
        from tools.teri_training import run_training

        result = run_training(args.config)
        status = result.get("status")
        exit_code = 0 if status == "completed" else 1
    except Exception as error:
        result = {"status": "failed", "error": f"{type(error).__name__}: {error}"}
        status = "failed"
        exit_code = 1
    finally:
        stop.set()
        monitor_thread.join(timeout=2)
        if sample is not None:
            try:
                peak, current = sample()
                state["peak"] = max(state["peak"], peak)
                state["current"] = current
                state["samples"] += 1
            except Exception as error:
                state["error"] = f"{type(error).__name__}: {error}"

    report = {
        "status": status,
        "trainer_result": result,
        "process_memory": {
            "source": "Windows GetProcessMemoryInfo",
            "sampling_interval_ms": 50,
            "sample_count": state["samples"],
            "peak_working_set_bytes": state["peak"] or None,
            "working_set_bytes_at_end": state["current"] or None,
            "error": state["error"],
        },
    }
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
