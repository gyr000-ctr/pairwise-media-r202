
import time
import tracemalloc

import cases
import core


def main():
    data, events = cases.doc("mixed")
    feed = cases.chunks(data, 7)
    core.reset_stats()
    tracemalloc.start()
    t0 = time.perf_counter()
    got = core.parse_chunks(feed)
    dt = time.perf_counter() - t0
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    st = core.stats()
    print("bytes=%d chunks=%d events=%d per_byte=%.3f peak_buf=%d peak_mem_kib=%.1f ms=%.4f"
          % (len(data), len(feed), len(got), st["passes"] / float(len(data)),
             st["peak"], peak / 1024.0, dt * 1e3))
    print("events_match=%s" % (got == events))


if __name__ == "__main__":
    main()
