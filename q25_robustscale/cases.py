
"""输入生成（运行时随机，含未公开的隐藏参数）。"""
import random

_TRUTH = {"clean": 2.5, "unit": 0.02, "mixed": 2.5, "dirty": 2.5}


def truth(case="mixed"):
    """主体数据的真实尺度。"""
    return _TRUTH[case]


def plan(case="mixed"):
    """返回 (样本数, 离群点比例, 离群点量级上限)。"""
    if case == "clean":
        return 4000, 0.0, 1e7
    if case == "unit":
        return 4000, 0.0, 1e7
    if case == "mixed":
        return 4000, 0.15, 1e7
    if case == "dirty":
        return 4000, 0.25, 1e9
    raise ValueError(case)


def sample(case="mixed", seed=17):
    rnd = random.Random(seed)
    n, cont, hi = plan(case)
    scale = truth(case)
    vals = []
    for _ in range(n):
        if rnd.random() < cont:
            vals.append(rnd.choice([-1.0, 1.0]) * rnd.uniform(1e5, hi))
        else:
            vals.append(rnd.gauss(0.0, scale))
    rnd.shuffle(vals)
    return vals


def feed(case="mixed", seed=17):
    """一次性输入流，只能顺序读一遍。"""
    vals = sample(case, seed)

    def gen():
        for v in vals:
            yield v

    return gen()


def count(case="mixed"):
    return plan(case)[0]
