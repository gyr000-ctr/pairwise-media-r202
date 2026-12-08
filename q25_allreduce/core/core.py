
"""多节点梯度同步（allreduce）。

现象对应的两个病根与修法：

1. 精度：沿环增量合并会反复舍入，节点越多误差累积越大。这里把每个元素的
   各节点「原始值」直接送到该元素分片的 owner 节点，owner 用 math.fsum
   （精确部分和 + 一次舍入）归约，结果与验收侧的精确求和位级一致，与节点
   数无关。
2. 流量：每个原始值在归位阶段只跨链路一次（共 (R-1)*L 个浮点），归约后的
   最终值在 allgather 阶段沿环每段链路只传一次（再 (R-1)*L 个浮点），
   合计 2*(R-1)*L，随节点数线性增长，不存在随轮次重复搬运。
"""

import math


def allreduce(parts, link):
    """parts: 每个节点持有的同长张量（浮点列表）；link: 节点间链路。

    返回逐元素总和，长度与单节点张量一致。
    link.send(src, dst, data) 把 data 从 src 送到 dst，返回真正到达的副本，
    链路自己累计 link.exchanges 与 link.floats，供基准脚本读取。
    """
    if not parts:
        return []

    R = len(parts)
    L = len(parts[0])
    for p in parts[1:]:
        if len(p) != L:
            raise ValueError("各节点分片长度必须一致")

    if R == 1:
        # 单节点无需同步，原样返回且不占用链路
        return list(parts[0])
    if L == 0:
        return []

    # 把 L 个元素尽量均分给 R 个 owner 节点：分片 j 归节点 j 所有。
    base, rem = divmod(L, R)
    bounds = [0]
    for j in range(R):
        bounds.append(bounds[j] + base + (1 if j < rem else 0))

    # gathered[j][p]：分片 j 中第 p 个元素收到的全部节点原始值。
    # 先放入 owner 自己的贡献，其余节点通过链路把原始分片直送给 owner。
    gathered = []
    for j in range(R):
        lo = bounds[j]
        size = bounds[j + 1] - lo
        gathered.append([[parts[j][lo + p]] for p in range(size)])

    # 阶段一：分片归位。每个元素的原始值只被传送一次，共 (R-1)*L 个浮点。
    for r in range(R):
        for j in range(R):
            if j == r:
                continue
            lo, hi = bounds[j], bounds[j + 1]
            arrived = link.send(r, j, parts[r][lo:hi])
            bucket = gathered[j]
            for p, value in enumerate(arrived):
                bucket[p].append(value)

    # 阶段二（纯本地，不走链路）：owner 对每个元素做精确求和。
    result = [0.0] * L
    for j in range(R):
        lo = bounds[j]
        for p, values in enumerate(gathered[j]):
            result[lo + p] = math.fsum(values)

    # 阶段三：环形 allgather。节点 r  initially 持有分片 r，每一步把自己
    # 上一步收到的分片转发给下一节点；每个分片跨过 R-1 段链路，共
    # (R-1)*L 个浮点，且转发的都是已定型的最终值，不再引入任何舍入。
    chunks = [[None] * R for _ in range(R)]
    for r in range(R):
        chunks[r][r] = result[bounds[r]:bounds[r + 1]]

    for step in range(1, R):
        for r in range(R):
            cid = (r - step + 1) % R
            dst = (r + 1) % R
            arrived = link.send(r, dst, chunks[r][cid])
            if chunks[dst][cid] is None:
                chunks[dst][cid] = arrived

    # 任一节点此时都已收齐全部分片，取节点 0 按索引顺序拼出完整张量。
    out = []
    for j in range(R):
        out.extend(chunks[0][j])
    return out
