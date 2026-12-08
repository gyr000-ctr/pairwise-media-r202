
"""公开检查：只验性质与预算，不给算法（隐藏构造在验收侧注入）。"""
import random
import sys
import time

import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def main():
    for case in ("flat", "mixed", "mono", "wide"):
        xs, k = cases.window(case)
        core.reset_stats()
        got = core.window_max(xs, k)
        st = core.stats()
        want = cases.baseline(xs, k)
        if got != want:
            fail("case=%s 结果与重扫语义不一致" % case)
        if st["peak"] > k:
            fail("case=%s 额外常驻 %d 个元素，超过窗口长度 %d" % (case, st["peak"], k))
    if core.window_max([1.0, 2.0, 3.0], 4) != []:
        fail("窗口长于数据时应返回空")
    for bad_k in (0, -3):
        try:
            core.window_max([1.0, 2.0], bad_k)
            fail("窗口长度非正应报错")
        except ValueError:
            pass

    rnd = random.Random(20261209)
    walk = []
    acc = 0.0
    for _ in range(777):
        acc += rnd.uniform(-1.0, 1.0)
        walk.append(acc)
    hidden_k = 33
    core.reset_stats()
    got = core.window_max(walk, hidden_k)
    if got != cases.baseline(walk, hidden_k):
        fail("隐藏构造下结果与重扫语义不一致")
    if core.stats()["peak"] > hidden_k:
        fail("隐藏构造下额外常驻超过窗口长度 %d" % hidden_k)

    xs, k = cases.window("speed")
    core.reset_stats()
    t0 = time.perf_counter()
    want = cases.baseline(xs, k)
    base = time.perf_counter() - t0
    best = None
    for _ in range(2):
        t0 = time.perf_counter()
        got = core.window_max(xs, k)
        dt = time.perf_counter() - t0
        best = dt if best is None else min(best, dt)
    if got != want:
        fail("基准数据上结果与重扫语义不一致")
    st = core.stats()
    if st["peak"] > k:
        fail("基准数据上额外常驻 %d 个元素，超过窗口长度 %d" % (st["peak"], k))
    ratio = base / best
    if ratio < 8.0:
        fail("加速比 %.2f 低于 8" % ratio)

    import bench
    bench.main()
    print("OK windowmax speedup=%.1f peak=%d" % (ratio, st["peak"]))
    sys.exit(0)


if __name__ == "__main__":
    main()
