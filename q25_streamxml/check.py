
"""公开检查：只验性质与预算，不给算法（隐藏构造在验收侧注入）。"""
import sys

import cases
import core


def fail(msg):
    print("FAIL", msg)
    sys.exit(1)


def main():
    for case in ("flat", "mixed", "dense"):
        data, want = cases.doc(case)
        feeds = (
            ("整段", [data]),
            ("逐字节", cases.chunks(data, 1)),
            ("七字节", cases.chunks(data, 7)),
            ("随机切", cases.split(data, 99)),
            ("随机切二", cases.split(data, 20261209)),
        )
        for label, feed in feeds:
            core.reset_stats()
            got = core.parse_chunks(feed)
            st = core.stats()
            if got != want:
                fail("case=%s %s 切分下事件序列与整段解析不一致" % (case, label))
            per_byte = st["passes"] / float(len(data))
            if per_byte > 1.4:
                fail("case=%s %s 切分下每字节扫描 %.3f 次，超过 1.4" % (case, label, per_byte))
            if st["peak"] > 256:
                fail("case=%s %s 切分下未解析缓冲峰值 %d 字节，超过 256" % (case, label, st["peak"]))

    if core.parse_chunks([]) != []:
        fail("空输入应返回空")
    data, _ = cases.doc("flat", seed=31)
    try:
        core.parse_chunks([data[:-3]])
        fail("片段在标签中途结束应报错")
    except ValueError:
        pass
    try:
        core.parse_chunks([b"<a><b", b"c"])
        fail("半截标签应报错")
    except ValueError:
        pass

    import bench
    bench.main()
    print("OK streamxml")
    sys.exit(0)


if __name__ == "__main__":
    main()
