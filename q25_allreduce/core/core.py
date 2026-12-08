
"""多节点梯度同步（现象：同步结果与单机串行累加对不上）。"""


def allreduce(parts, link):
    """parts: 每个节点持有的同长张量（浮点列表）；link: 节点间链路。

    返回逐元素总和，长度与单节点张量一致。
    link.send(src, dst, data) 把 data 从 src 送到 dst，返回真正到达的副本，
    链路自己累计 link.exchanges 与 link.floats，供基准脚本读取。
    """
    raise NotImplementedError
