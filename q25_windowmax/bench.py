
import time
import tracemalloc

import cases
import core


def main():
    xs, k = cases.window("speed")
    t0 = time.perf_counter()
    want = cases.baseline(xs, k)
    base_ms = (time.perf_counter() - t0) * 1e3
    core.reset_stats()
    tracemalloc.start()
    best = None
    for _ in range(2):
        t0 = time.perf_counter()
        got = core.window_max(xs, k)
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    st = core.stats()
    print("n=%d k=%d base_ms=%.3f impl_ms=%.3f speedup=%.1f peak_elems=%d peak_mem_kib=%.1f"
          % (len(xs), k, base_ms, best * 1e3, base_ms / (best * 1e3), st["peak"], peak / 1024.0))
    print("same=%s" % (got == want))


if __name__ == "__main__":
    main()
