
"""输入生成（运行时随机，含未公开的隐藏参数）。"""
import random


def plan(case="ragged"):
    """返回 (批, 查询长, 键长, 维度, 打分尺度)。"""
    if case == "aligned":
        return 3, 4, 4, 4, 1.0
    if case == "ragged":
        return 4, 5, 7, 4, 2.0
    if case == "sharp":
        return 3, 4, 6, 4, 300.0
    if case == "allmask":
        return 4, 5, 7, 4, 2.0
    raise ValueError(case)


def attn(case="ragged", seed=13):
    """返回 (q, k, v, mask)。"""
    rnd = random.Random(seed)
    B, Sq, Sk, D, scale = plan(case)
    q = [[[rnd.uniform(-1.0, 1.0) * scale for _ in range(D)] for _ in range(Sq)]
         for _ in range(B)]
    k = [[[rnd.uniform(-1.0, 1.0) * scale for _ in range(D)] for _ in range(Sk)]
         for _ in range(B)]
    v = [[[rnd.uniform(-1.0, 1.0) for _ in range(D)] for _ in range(Sk)]
         for _ in range(B)]
    masks = []
    for b in range(B):
        if case == "aligned":
            row = [1.0] * Sk
        elif case == "allmask" and b == 2:
            row = [0.0] * Sk
        elif case == "allmask" and b == 0:
            row = [1.0] * Sk
        else:
            valid = rnd.randrange(1, Sk + 1)
            keep = set(rnd.sample(range(Sk), valid))
            row = [1.0 if i in keep else 0.0 for i in range(Sk)]
        masks.append(row)
    return q, k, v, masks
