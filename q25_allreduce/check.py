
"""公开检查：只验性质与预算，不给算法（隐藏构造在验收侧注入）。"""
import math
import sys

import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def true_sum(parts, i):
    return math.fsum(p[i] for p in parts)


def main():
    for case in ("triple", "mixed", "wide"):
        parts = cases.ranks(case)
        R, L = len(parts), len(parts[0])
        link = cases.Link()
        got = core.allreduce(parts, link)
        if len(got) != L:
            fail("case=%s 结果长度不是 %d" % (case, L))
        worst = max(abs(got[i] - true_sum(parts, i)) for i in range(L))
        if worst > 1e-12:
            fail("case=%s 与精确求和的最大偏差 %.3e 超过 1e-12" % (case, worst))
        budget = 4 * (R - 1) * L * 1.05
        floor = (R - 1) * L * 0.5
        if link.floats > budget:
            fail("case=%s 链路传送 %d 个浮点，超过预算 %.0f" % (case, link.floats, budget))
        if link.floats < floor:
            fail("case=%s 链路只传送 %d 个浮点，明显没有真正同步" % (case, link.floats))
        rev = list(reversed(parts))
        got2 = core.allreduce(rev, cases.Link())
        worst2 = max(abs(got2[i] - true_sum(rev, i)) for i in range(L))
        if worst2 > 1e-12:
            fail("case=%s 节点顺序反转后偏差 %.3e" % (case, worst2))

    one = [[0.5, -2.0, 3.25]]
    link = cases.Link()
    if core.allreduce(one, link) != [0.5, -2.0, 3.25]:
        fail("单节点时必须原样返回")
    if link.floats != 0:
        fail("单节点时不该占用链路")
    if core.allreduce([], cases.Link()) != []:
        fail("空输入应返回空")
    try:
        core.allreduce([[1.0], [2.0, 3.0]], cases.Link())
        fail("分片长度不一致应报错")
    except ValueError:
        pass

    import bench
    bench.main()
    print("OK allreduce")
    sys.exit(0)


if __name__ == "__main__":
    main()
