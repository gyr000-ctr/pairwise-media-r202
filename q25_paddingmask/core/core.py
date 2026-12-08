# q25_paddingmask
"""批内注意力（补齐掩码）。

约束与实现对应关系：

1. 批维上逐样本独立计算，样本之间不共享任何打分矩阵或中间数组。
   因此某个样本的掩码整行为 0（所有键都被补齐）时，只可能让该样本
   输出精确零向量，绝不会产生 inf/nan，也不可能污染同批其它样本。
2. 每个查询行只申请一条长度 ``Sk`` 的打分行，并在原地把它改写为
   softmax 权重；同一时刻持有的打分量峰值为 ``Sk`` 个元素，
   不超过单个样本打分矩阵的 ``Sq * Sk``（``Sq >= 1``）。
3. softmax 先减去行内最大分再取指数，打分尺度放大到几百
   （点积可达 1e5 量级）也不会溢出；被 mask 的键不参与最大值、
   分母与加权求和，对应权重恒为精确 ``0.0``，即使其 V 被换成
   ``1e300`` 也不会参与结果。
4. 某样本整行键都被 mask 时，该样本所有查询位置返回精确 ``0.0`` 向量。

仅使用 Python 标准库。
"""

import math

__all__ = ("attention", "reset_stats", "stats")

#: 本次（自上次 reset_stats 起）调用同时持有的打分量峰值，单位：元素个数。
_STATS = {"peak": 0}


def reset_stats():
    """清零工作区峰值统计。"""
    _STATS["peak"] = 0


def stats():
    """返回统计快照：``{"peak": 峰值打分量元素数}``。"""
    return dict(_STATS)


def _sample_attention(qb, kb, vb, mb):
    """计算单个样本的注意力。

    参数均为单个样本：``qb`` 为 ``[Sq][Dq]``，``kb``/``vb`` 为
    ``[Sk][Dq]``/``[Sk][Dv]``，``mb`` 为长度 ``Sk`` 的 0/1 掩码。

    返回 ``(out, peak_score_cells)``，其中 ``out`` 为 ``[Sq][Dv]``，
    ``peak_score_cells`` 是该样本计算期间同时持有的打分元素数峰值。
    """
    sq = len(qb)
    sk = len(kb)
    if len(mb) != sk:
        raise ValueError(
            "mask 长度 %d 与键长 %d 不一致" % (len(mb), sk)
        )

    if sq == 0:
        return [], 0

    dq = len(qb[0])
    for i in range(sq):
        if len(qb[i]) != dq:
            raise ValueError("同一批查询的维度不一致")
    for j in range(sk):
        if len(kb[j]) != dq:
            raise ValueError("查询维度 %d 与键维度 %d 不一致"
                             % (dq, len(kb[j])))

    dv = len(vb[0]) if sk > 0 else dq
    for j in range(sk):
        if len(vb[j]) != dv:
            raise ValueError("值向量维度不一致：期望 %d，实际 %d"
                             % (dv, len(vb[j])))

    # 没有任何键：所有查询位置输出精确零向量。
    if sk == 0:
        return [[0.0] * dv for _ in range(sq)], 0

    out = []
    # 每条查询行只持有一条 Sk 长度的打分行（原地复用为权重行）。
    peak_score_cells = sk

    for i in range(sq):
        qi = qb[i]

        # scores 先存原始点积；mask 位置保持占位，稍后强制权重为 0。
        scores = [0.0] * sk
        max_score = -math.inf
        valid = False
        for j in range(sk):
            if mb[j] > 0.0:  # 与验收口径一致：>0 即有效键
                kj = kb[j]
                s = 0.0
                for d in range(dq):
                    s += qi[d] * kj[d]
                scores[j] = s
                if s > max_score:
                    max_score = s
                valid = True

        if not valid:
            # 整行都被补齐 mask：精确零向量（正零，非 -0.0）。
            out.append([0.0] * dv)
            continue

        # 稳定 softmax：减去行内最大值后 exp，差值 <= 0，不会溢出。
        for j in range(sk):
            if mb[j] > 0.0:
                scores[j] = math.exp(scores[j] - max_score)
            else:
                # 补齐位置权重精确为 0，且永不参与后续求和。
                scores[j] = 0.0

        # fsum 给出去序无关的精确舍入求和，键顺序打乱时结果保持一致。
        denom = math.fsum(scores)
        inv_denom = 1.0 / denom
        for j in range(sk):
            if mb[j] > 0.0:
                scores[j] *= inv_denom

        # 加权求和；显式跳过 mask 位置，被补齐的 V（哪怕是 1e300）不被读取。
        row = [0.0] * dv
        for d in range(dv):
            row[d] = math.fsum(
                scores[j] * vb[j][d]
                for j in range(sk)
                if mb[j] > 0.0
            )
        out.append(row)

    return out, peak_score_cells


def attention(q, k, v, mask):
    """批内注意力。

    ``q/k/v`` 形状为 ``[B][序列][维度]``，``mask`` 为 ``[B][Sk]``，
    其中 1 表示有效键、0 表示补齐。返回 ``[B][Sq][Dv]``。

    批维不一致或掩码长度与键长不一致时抛出 ``ValueError``。
    某个样本的掩码全为 0 时，该样本输出为精确零向量。
    ``stats()["peak"]`` 报告本次调用同时持有的打分量元素数峰值。
    """
    if len(q) != len(k) or len(q) != len(v) or len(q) != len(mask):
        raise ValueError(
            "批维不一致：q=%d, k=%d, v=%d, mask=%d"
            % (len(q), len(k), len(v), len(mask))
        )

    result = []
    call_peak = 0
    for b in range(len(q)):
        sample_out, sample_peak = _sample_attention(
            q[b], k[b], v[b], mask[b]
        )
        result.append(sample_out)
        if sample_peak > call_peak:
            call_peak = sample_peak

    if call_peak > _STATS["peak"]:
        _STATS["peak"] = call_peak
    return result
