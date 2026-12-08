
"""输入生成（运行时随机，含未公开的隐藏参数）。"""
import random


def baseline(xs, k):
    """每次重扫窗口的基准实现，只用于对比，不参与验收。"""
    n = len(xs)
    out = []
    for i in range(n - k + 1):
        m = xs[i]
        for j in range(i + 1, i + k):
            if xs[j] > m:
                m = xs[j]
        out.append(m)
    return out


def plan(case="mixed"):
    """返回 (长度, 窗口长度)。"""
    if case == "speed":
        return 8000, 256
    if case == "flat":
        return 200, 1
    if case == "mixed":
        return 300, 7
    if case == "mono":
        return 500, 40
    if case == "wide":
        return 400, 400
    raise ValueError(case)


def window(case="mixed", seed=3):
    rnd = random.Random(seed)
    n, k = plan(case)
    xs = [float(rnd.randrange(0, 1000)) for _ in range(n)]
    if case == "mono":
        xs = sorted(xs, reverse=True)
    return xs, k
