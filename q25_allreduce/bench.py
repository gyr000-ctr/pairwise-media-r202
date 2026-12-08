
import math
import time
import tracemalloc

import cases
import core


def main():
    parts = cases.ranks("wide")
    R, L = len(parts), len(parts[0])
    link = cases.Link()
    tracemalloc.start()
    t0 = time.perf_counter()
    out = None
    for _ in range(50):
        out = core.allreduce(parts, link)
    dt = (time.perf_counter() - t0) / 50
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    dev = max(abs(out[i] - math.fsum(p[i] for p in parts)) for i in range(L))
    print("nodes=%d elems=%d exchanges=%d wire_floats=%d peak_mem_kib=%.1f ms=%.4f"
          % (R, L, link.exchanges // 50, link.floats // 50, peak / 1024.0, dt * 1e3))
    print("max_dev=%.3e" % dev)


if __name__ == "__main__":
    main()
