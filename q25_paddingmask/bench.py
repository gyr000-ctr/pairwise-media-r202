
import time
import tracemalloc

import cases
import core


def main():
    q, k, v, m = cases.attn("ragged")
    core.reset_stats()
    tracemalloc.start()
    t0 = time.perf_counter()
    out = core.attention(q, k, v, m)
    dt = time.perf_counter() - t0
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    st = core.stats()
    bad = sum(1 for b in out for row in b for x in row
              if x != x or x == float("inf") or x == float("-inf"))
    print("batch=%d query=%d keys=%d peak_scores=%d peak_mem_kib=%.1f ms=%.4f"
          % (len(q), len(q[0]), len(k[0]), st["peak"], peak / 1024.0, dt * 1e3))
    print("nonfinite=%d" % bad)


if __name__ == "__main__":
    main()
