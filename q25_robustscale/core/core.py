
"""鲁棒尺度估计（现象：混进离群点后估计值涨到几十万）。

采用中位数绝对偏差（MAD, Median Absolute Deviation）：

    scale = 1.4826 * median(|x_i - median(x)|)

性质：
- 崩溃点 50%：只要离群点不超过半数，中位数与 MAD 都不受影响，
  25% 比例、任意量级的离群点无法把估计值顶偏；
- 正态一致性：常数 1.4826 使 MAD 在正态主体数据上无偏估计标准差；
- 尺度等变：数据整体乘正常数 c，估计值严格乘 c（仅浮点舍入级误差）；
- 输入流只顺序迭代一遍，每个元素最多读取一次，之后只在本地缓存上计算。
"""

_STATS = {"reads": 0}

# 正态分布下的一致性常数：1.4826 * MAD -> 标准差
_NORMAL_CONSISTENCY = 1.4826


def reset_stats():
    _STATS["reads"] = 0


def stats():
    return dict(_STATS)


def _median(sorted_vals):
    """已排序列表的中位数（偶数个时取中间两个的均值）。"""
    m = len(sorted_vals) // 2
    if len(sorted_vals) % 2:
        return sorted_vals[m]
    return (sorted_vals[m - 1] + sorted_vals[m]) * 0.5


def robust_scale(xs):
    """返回一个标量，表示 xs 的主体尺度。xs 是一次性数据流。

    stats() 的 reads 报从 xs 读到的元素个数：流只迭代一遍，
    每个元素恰好读取一次，排序等后续操作只访问本地缓存。
    """
    data = []
    reads = 0
    for x in xs:
        data.append(x)
        reads += 1
    _STATS["reads"] = reads

    if not data:
        raise ValueError("robust_scale 需要至少一个元素，收到空输入")

    data.sort()
    center = _median(data)

    # 仅在缓存上计算，不再触碰输入流
    deviations = sorted(abs(x - center) for x in data)
    mad = _median(deviations)
    return _NORMAL_CONSISTENCY * mad
