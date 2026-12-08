
"""批内注意力（现象：整行被补齐 mask 掉之后输出出现非有限值）。"""

_STATS = {"peak": 0}


def reset_stats():
    _STATS["peak"] = 0


def stats():
    return dict(_STATS)


def attention(q, k, v, mask):
    """q/k/v: [批][序列][维度]；mask: [批][键长]，1 表示有效、0 表示补齐。

    返回 [批][查询长][维度]。整行都取不到有效键的位置输出必须是零向量。
    stats() 的 peak 报本次调用同时持有的打分量（元素个数）。
    """
    raise NotImplementedError
