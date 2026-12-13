"""What a result ran on (constitution II): best effort, standard library only."""
import ctypes
import os
import platform
import subprocess


def _memory_gb() -> float | None:
    try:
        if os.name == "nt":
            class Status(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                            ("avail", ctypes.c_ulonglong), ("page_total", ctypes.c_ulonglong),
                            ("page_avail", ctypes.c_ulonglong), ("virtual_total", ctypes.c_ulonglong),
                            ("virtual_avail", ctypes.c_ulonglong), ("extended", ctypes.c_ulonglong)]
            status = Status()
            status.length = ctypes.sizeof(Status)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
            return round(status.total / 2 ** 30)
        if os.path.exists("/proc/meminfo"):
            with open("/proc/meminfo") as f:
                return round(int(f.readline().split()[1]) / 2 ** 20)
        out = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=5).stdout
        return round(int(out) / 2 ** 30)
    except Exception:  # noqa: BLE001 - a missing number is fine, a failed run is not
        return None


def _os() -> str:
    """Windows 11 still says release "10"; its build number tells them apart (22000 and later is 11)."""
    if platform.system() == "Windows":
        build = platform.version().split(".")[-1]
        if build.isdigit():
            return f"Windows {11 if int(build) >= 22000 else platform.release()} (build {build})"
    return f"{platform.system()} {platform.release()}"


def info(gpu_used: bool = False) -> dict:
    return {"os": _os(), "processor": platform.processor() or platform.machine(),
            "cores": os.cpu_count(), "memory_gb": _memory_gb(), "gpu_used": gpu_used}
