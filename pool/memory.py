"""Run many jobs side by side without running out of memory.

Most jobs need little memory, a few need a lot (very fine meshes). Run naively, a handful of big
ones land together and the computer runs out: workers die with MemoryError, or the system stops
them. run_tasks() avoids that:

  - light tasks share a pool of worker processes, as usual;
  - a heavy task gets a process of its own that ends with the task, so its memory is given back at
    once instead of staying with a worker;
  - heavy tasks start only while they fit in a memory budget (biggest first), and very big ones only
    when no other heavy task runs; light tasks fill the other places meanwhile;
  - a task that runs out of memory is put back and tried once more on its own, when nothing heavy runs
    and enough memory is free; only then is it reported as failed.

The memory a task needs is an estimate given by the caller (est_gb); for pool jobs it is the job's
"ram_gb".
"""
import collections, pathlib, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from concurrent.futures.process import BrokenProcessPool

HEAVY_GB = 1.0      # tasks estimated above this run in a process of their own
SOLO_GB = 20.0      # tasks estimated above this run only when no other heavy task runs
LIGHT_GB = 0.5      # what a light task may take at most


def ram_gb():
    """(total, free right now) memory of this computer in GB, or (None, None) if it can't be read."""
    try:
        if sys.platform.startswith("win"):
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.ullTotalPhys / 2**30, m.ullAvailPhys / 2**30
        if pathlib.Path("/proc/meminfo").exists():
            info = {l.split(":")[0]: int(l.split()[1]) for l in pathlib.Path("/proc/meminfo").read_text().splitlines() if l.split()[1:2]}
            return info["MemTotal"] / 2**20, info.get("MemAvailable", info["MemFree"]) / 2**20
        if sys.platform == "darwin":
            total = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout) / 2**30
            page = int(subprocess.run(["sysctl", "-n", "hw.pagesize"], capture_output=True, text=True).stdout)
            vm = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
            pages = {k.strip(): int(v.strip().rstrip(".")) for k, v in (l.split(":") for l in vm.splitlines()[1:] if ":" in l)}
            free = sum(pages.get(k, 0) for k in ("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable"))
            return total, min(total, free * page / 2**30)
    except Exception:
        pass
    return None, None


def peak_gb():
    """Most memory this process has used so far, in GB (None if it can't be read)."""
    try:
        if sys.platform.startswith("win"):
            import ctypes
            from ctypes import wintypes

            class PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
            m = PMC()
            m.cb = ctypes.sizeof(PMC)
            k32 = ctypes.windll.kernel32
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            info = k32.K32GetProcessMemoryInfo          # 64-bit process handle: the types must be given
            info.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
            info.restype = wintypes.BOOL
            if not info(k32.GetCurrentProcess(), ctypes.byref(m), m.cb):
                return None
            return round(max(m.PeakWorkingSetSize, m.PeakPagefileUsage) / 2**30, 2)
        import resource
        r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(r / (2**30 if sys.platform == "darwin" else 2**20), 2)   # bytes on macOS, KB elsewhere
    except Exception:
        return None


def out_of_memory(exc):
    """True when a task failed for lack of memory, not because of a fault in the task itself."""
    return isinstance(exc, (MemoryError, BrokenProcessPool)) or "MemoryError" in repr(exc)


def run_tasks(tasks, fn, workers, est_gb=lambda t: 0.0, budget_gb=None, on_done=None, log=print,
              recycle=100, poll=5.0):
    """Run fn(task) for every task in worker processes, at most `workers` at a time.

    on_done(task, result, error) is called in this process as each task ends: error is None on success,
    otherwise the exception (after the one retry for lack of memory). budget_gb: most memory heavy tasks may
    use together (default: three quarters of what is free now, less what the light tasks may take).
    recycle: after this many light tasks per worker, the light workers are replaced, so memory they keep
    does not pile up. fn must be a top-level function (it is sent to other processes); it should let
    MemoryError through rather than catch it.
    """
    on_done = on_done or (lambda *a: None)
    _, free = ram_gb()
    if budget_gb is None:
        budget_gb = max(2.0, 0.75 * free - LIGHT_GB * workers) if free is not None else 1e9

    tasks = list(tasks)
    light = collections.deque(t for t in tasks if est_gb(t) <= HEAVY_GB)
    heavy = sorted((t for t in tasks if est_gb(t) > HEAVY_GB), key=est_gb, reverse=True)
    again = []                         # tasks that ran out of memory once; each is tried again on its own
    tried = {}                         # id(task) -> times it ran out of memory
    pool, pool_jobs = None, 0
    running = {}                       # future -> (task, own executor or None, alone)

    def heavy_used():
        return sum(est_gb(t) for t, ex, _ in running.values() if ex is not None)

    def room():
        r = budget_gb - heavy_used()
        _, now = ram_gb()
        if now is not None:            # other programs may have taken memory meanwhile
            n_light = sum(1 for _, ex, _ in running.values() if ex is None)
            r = min(r, 0.9 * now - LIGHT_GB * n_light)
        return r

    def start_own(task, alone):
        ex = ProcessPoolExecutor(max_workers=1)
        running[ex.submit(fn, task)] = (task, ex, alone)

    def failed(task, exc):
        k = tried.get(id(task), 0) + 1
        tried[id(task)] = k
        if out_of_memory(exc) and k == 1:
            again.append(task)
            log(f"  out of memory: {_name(task)}; tried again on its own later")
        else:
            on_done(task, None, exc)

    try:
        while light or heavy or again or running:
            if pool is not None and pool_jobs >= recycle * workers and not any(ex is None for _, ex, _ in running.values()):
                pool.shutdown(wait=True)
                pool, pool_jobs = None, 0
            alone_running = any(a for _, _, a in running.values())
            heavy_running = any(ex is not None for _, ex, _ in running.values())
            # A task that ran out of memory before: alone, when nothing heavy runs and enough memory is free.
            if again and not heavy_running and len(running) < workers:
                need = max(est_gb(again[0]), LIGHT_GB) * 1.2
                _, now = ram_gb()
                if now is None or now >= need:
                    start_own(again.pop(0), True)
                    continue
            if not alone_running:
                for t in list(heavy):
                    if len(running) >= workers:
                        break
                    big = est_gb(t) > SOLO_GB
                    if big and heavy_running:
                        continue
                    if est_gb(t) <= room():
                        heavy.remove(t)
                        start_own(t, big)
                        heavy_running = True
                        if big:
                            break
            # Light tasks fill the other places; not while a retry waits for room (it would never get any).
            while light and len(running) < workers and not again and (pool is None or pool_jobs < recycle * workers):
                if pool is None:
                    pool = ProcessPoolExecutor(max_workers=workers)
                t = light.popleft()
                running[pool.submit(fn, t)] = (t, None, False)
                pool_jobs += 1
            if not running:
                if again:                  # nothing else runs: try it now, whatever the memory says
                    start_own(again.pop(0), True)
                    continue
                if heavy and not light:    # nothing fits the budget even alone: run the biggest anyway, alone
                    start_own(heavy.pop(0), True)
                    continue
                time.sleep(poll)
                continue
            ready, _ = wait(list(running), timeout=poll, return_when=FIRST_COMPLETED)
            broken = False
            for fut in ready:
                task, ex, _ = running.pop(fut)
                try:
                    res = fut.result()
                except BrokenProcessPool as e:
                    broken = broken or ex is None
                    failed(task, e)
                except Exception as e:
                    failed(task, e)
                else:
                    on_done(task, res, None)
                if ex is not None:
                    ex.shutdown(wait=False)
            if broken:                 # the system stopped a shared worker: every light task in it is lost
                for fut, (task, ex, _) in list(running.items()):
                    if ex is None:
                        running.pop(fut)
                        failed(task, BrokenProcessPool("worker stopped"))
                pool.shutdown(wait=False, cancel_futures=True)
                pool, pool_jobs = None, 0
    finally:
        if pool is not None:
            pool.shutdown(wait=False, cancel_futures=True)
        for _, ex, _ in running.values():
            if ex is not None:
                ex.shutdown(wait=False, cancel_futures=True)


def _name(task):
    if isinstance(task, dict):
        return task.get("id", "?")
    if isinstance(task, (tuple, list)) and task:
        return str(task[0])
    return str(task)
