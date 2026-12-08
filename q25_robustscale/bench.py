
import time
import tracemalloc

import cases
import core


def main():
    core.reset_stats()
    tracemalloc.start()
    t0 = time.perf_counter()
    est = core.robust_scale(cases.feed("dirty"))
    dt = time.perf_counter() - t0
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    st = core.stats()
    true = cases.truth("dirty")
    print("n=%d reads=%d est=%.6f true=%.6f rel=%.4f peak_mem_kib=%.1f ms=%.4f"
          % (cases.count("dirty"), st["reads"], est, true, est / true - 1.0,
             peak / 1024.0, dt * 1e3))
    print("bounded=%s" % (0.4 * true <= est <= 2.5 * true))


if __name__ == "__main__":
    main()
