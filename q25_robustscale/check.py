
"""公开检查：只验性质与预算，不给算法（隐藏构造在验收侧注入）。"""
import random
import sys

import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def main():
    for case in ("clean", "unit"):
        core.reset_stats()
        est = core.robust_scale(cases.feed(case))
        st = core.stats()
        n = cases.count(case)
        true = cases.truth(case)
        rel = abs(est / true - 1.0)
        if rel > 0.06:
            fail("case=%s 相对误差 %.4f 超过 0.06" % (case, rel))
        if st["reads"] > n:
            fail("case=%s 读了 %d 次，超过元素个数 %d" % (case, st["reads"], n))

    for case in ("mixed", "dirty"):
        core.reset_stats()
        est = core.robust_scale(cases.feed(case))
        st = core.stats()
        n = cases.count(case)
        true = cases.truth(case)
        ratio = est / true
        if not (0.4 <= ratio <= 2.5):
            fail("case=%s 估计值是真值的 %.3f 倍，超出 0.4~2.5" % (case, ratio))
        if st["reads"] > n:
            fail("case=%s 读了 %d 次，超过元素个数 %d" % (case, st["reads"], n))

    rnd = random.Random(20261209)
    true = 2.5
    hidden = []
    for _ in range(4000):
        if rnd.random() < 0.25:
            hidden.append(rnd.choice([-1.0, 1.0]) * rnd.uniform(1e6, 1e10))
        else:
            hidden.append(rnd.gauss(0.0, true))
    core.reset_stats()
    est = core.robust_scale(hidden)
    if not (0.4 * true <= est <= 2.5 * true):
        fail("隐藏构造下估计值 %.6g 超出有界区间" % est)
    if core.stats()["reads"] > len(hidden):
        fail("隐藏构造下读取次数超过元素个数")

    xs = cases.sample("mixed")
    base = core.robust_scale(list(xs))
    for c in (3.0, 1e-3, 250.0):
        got = core.robust_scale([c * x for x in xs])
        if abs(got - c * base) > 1e-9 * abs(c * base):
            fail("整体乘上 %g 后估计值没有同比例变化" % c)

    try:
        core.robust_scale([])
        fail("空输入应报错")
    except ValueError:
        pass

    import bench
    bench.main()
    print("OK robustscale")
    sys.exit(0)


if __name__ == "__main__":
    main()
