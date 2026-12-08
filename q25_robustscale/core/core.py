
"""鲁棒尺度估计（现象：混进离群点后估计值涨到几十万）。"""

_STATS = {"reads": 0}


def reset_stats():
    _STATS["reads"] = 0


def stats():
    return dict(_STATS)


def robust_scale(xs):
    """返回一个标量，表示 xs 的主体尺度。xs 是一次性数据流。

    stats() 的 reads 报从 xs 读到的元素个数。
    """
    raise NotImplementedError
