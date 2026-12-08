
"""输入生成（运行时随机，含未公开的隐藏参数）。"""


class Link:
    """节点间链路：一次 send 表示把一段浮点数据从 src 搬到 dst，并累计计数。"""

    def __init__(self):
        self.exchanges = 0
        self.floats = 0

    def send(self, src, dst, data):
        self.exchanges += 1
        self.floats += len(data)
        return list(data)


def plan(case="mixed"):
    """返回 (节点数, 张量长度, 大数尺度)。"""
    if case == "triple":
        return 3, 18, 1e16
    if case == "mixed":
        return 4, 20, 1e16
    if case == "wide":
        return 8, 24, 1e16
    raise ValueError(case)


def ranks(case="mixed", seed=7):
    """每个节点持有的分片张量：大数与小数交错，用来放大累加顺序的差异。"""
    import random

    rnd = random.Random(seed)
    R, L, B = plan(case)
    parts = [[] for _ in range(R)]
    for _ in range(L):
        vals = [0.0] * R
        bigs = [r for r in range(R) if r % 2 == 0]
        for j, r in enumerate(bigs):
            vals[r] = B if j % 2 == 0 else -B
        for r in range(R):
            if r % 2 == 1:
                vals[r] = rnd.uniform(-2.0, 2.0)
        for r in range(R):
            parts[r].append(vals[r])
    return parts
