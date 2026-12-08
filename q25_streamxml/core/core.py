
"""流式 XML 片段解析（现象：按任意位置切开后事件序列与整段不一致）。"""

_STATS = {"passes": 0, "peak": 0}


def reset_stats():
    _STATS["passes"] = 0
    _STATS["peak"] = 0


def stats():
    return dict(_STATS)


def parse_chunks(chunks):
    """chunks: 任意块长的字节片段序列。

    返回事件列表 [(kind, name)]，kind 取 "start"/"end"/"empty"。
    stats() 的 passes 报累计扫描字节数，peak 报未解析缓冲的峰值字节数。
    """
    raise NotImplementedError
