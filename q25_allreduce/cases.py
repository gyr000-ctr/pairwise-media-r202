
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
    """返回 (节点数, 张量长度)。"""
    if case == "triple":
        return 3, 18
    if case == "mixed":
        return 4, 20
    if case == "wide":
        return 8, 24
    raise ValueError(case)


def ranks(case="mixed", seed=7):
    """每个节点持有的分片张量：量级适中、符号随机。"""
    import random

    rnd = random.Random(seed)
    R, L = plan(case)
    return [[rnd.uniform(-2.0, 2.0) for _ in range(L)] for _ in range(R)]
