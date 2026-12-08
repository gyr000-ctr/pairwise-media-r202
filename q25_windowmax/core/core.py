
"""滑动窗口最大值（现象：基准每次把窗口重扫一遍，数据一大就跑不动）。"""

_STATS = {"peak": 0}


def reset_stats():
    _STATS["peak"] = 0


def stats():
    return dict(_STATS)


def window_max(xs, k):
    """xs: 浮点序列；k: 窗口长度。

    返回每个完整窗口的最大值（窗口长度不足 k 时不出结果）。
    stats() 的 peak 报本次调用额外常驻的元素个数。
    """
    raise NotImplementedError
