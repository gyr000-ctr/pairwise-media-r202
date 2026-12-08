
"""公开检查：只验性质与预算，不给算法（隐藏构造在验收侧注入）。"""
import random
import sys

import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def flat(block):
    return [x for row in block for x in row]


def close(a, b, tol=1e-12):
    return len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))


def finite(block):
    for row in block:
        for x in row:
            if x != x or x == float("inf") or x == float("-inf"):
                return False
    return True


def main():
    for case in ("aligned", "ragged", "sharp"):
        q, k, v, m = cases.attn(case)
        core.reset_stats()
        whole = core.attention(q, k, v, m)
        st = core.stats()
        sq, sk = len(q[0]), len(k[0])
        if len(whole) != len(q):
            fail("case=%s 批维丢失" % case)
        for b in range(len(q)):
            if len(whole[b]) != sq:
                fail("case=%s 第 %d 个样本查询维丢失" % (case, b))
            if not finite(whole[b]):
                fail("case=%s 第 %d 个样本出现非有限值" % (case, b))
            one = core.attention([q[b]], [k[b]], [v[b]], [m[b]])
            if not close(flat(one[0]), flat(whole[b]), 1e-12):
                fail("case=%s 第 %d 个样本整批与逐样本不一致" % (case, b))
        if st["peak"] > sq * sk:
            fail("case=%s 工作区峰值 %d 超过单个样本打分矩阵 %d" % (case, st["peak"], sq * sk))

    q, k, v, m = cases.attn("allmask")
    out = core.attention(q, k, v, m)
    zeroed = 0
    for b in range(len(q)):
        if sum(1 for x in m[b] if x > 0) == 0:
            zeroed += 1
            for row in out[b]:
                if any(x != 0.0 for x in row):
                    fail("整行补齐的位置必须输出零向量")
    if zeroed == 0:
        fail("构造里没有整行补齐的样本")

    q, k, v, m = cases.attn("ragged")
    out = core.attention(q, k, v, m)
    dim = len(v[0][0])
    const = [0.5 + 0.25 * d for d in range(dim)]
    vc = [[list(const) for _ in range(len(k[b]))] for b in range(len(q))]
    outc = core.attention(q, k, vc, m)
    for b in range(len(q)):
        for row in outc[b]:
            if not close(row, const, 1e-12):
                fail("有效值行全相同时输出应收敛到该常量")

    vp = [[(list(v[b][t]) if m[b][t] > 0 else [1e300] * dim) for t in range(len(k[b]))]
          for b in range(len(q))]
    outp = core.attention(q, k, vp, m)
    for b in range(len(q)):
        if not close(flat(outp[b]), flat(out[b]), 1e-12):
            fail("被补齐的键参与了计算")

    rnd = random.Random(20261209)
    orders = []
    for _ in range(len(q)):
        order = list(range(len(k[0])))
        rnd.shuffle(order)
        orders.append(order)
    k2 = [[k[b][t] for t in order] for b, order in enumerate(orders)]
    v2 = [[v[b][t] for t in order] for b, order in enumerate(orders)]
    m2 = [[m[b][t] for t in order] for b, order in enumerate(orders)]
    out2 = core.attention(q, k2, v2, m2)
    for b in range(len(q)):
        if not close(flat(out2[b]), flat(out[b]), 1e-12):
            fail("键顺序打乱后结果发生变化")

    try:
        core.attention(q, k[:-1], v, m)
        fail("批维不一致应报错")
    except ValueError:
        pass
    try:
        core.attention([q[0]], [k[0]], [v[0]], [m[0] + [1.0]])
        fail("掩码长度与键长不一致应报错")
    except ValueError:
        pass

    import bench
    bench.main()
    print("OK paddingmask")
    sys.exit(0)


if __name__ == "__main__":
    main()
