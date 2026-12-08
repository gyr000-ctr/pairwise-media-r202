
"""输入生成（运行时随机，含未公开的隐藏参数）。"""
import random


def plan(case="mixed"):
    """返回 (元素个数, 文本段最长)。"""
    if case == "flat":
        return 20, 40
    if case == "mixed":
        return 30, 4000
    if case == "dense":
        return 200, 3
    raise ValueError(case)


def doc(case="mixed", seed=5):
    """返回 (整段字节, 期望事件列表)。事件形如 ("start"|"end"|"empty", 名字)。"""
    rnd = random.Random(seed)
    nelem, textlen = plan(case)
    out = bytearray(b"<root>")
    events = [("start", "root")]
    stack = []
    for _ in range(nelem):
        name = "n%d" % rnd.randrange(1000)
        r = rnd.random()
        if r < 0.45 or not stack:
            out += ("<" + name + ' a="%d">' % rnd.randrange(10)).encode()
            events.append(("start", name))
            stack.append(name)
        elif r < 0.65:
            out += ("<" + name + " />").encode()
            events.append(("empty", name))
        elif r < 0.9:
            closed = stack.pop()
            out += ("</" + closed + ">").encode()
            events.append(("end", closed))
        else:
            out += ("t" * rnd.randrange(1, textlen)).encode()
    while stack:
        closed = stack.pop()
        out += ("</" + closed + ">").encode()
        events.append(("end", closed))
    out += b"</root>"
    events.append(("end", "root"))
    return bytes(out), events


def chunks(data, size):
    """按固定块长切分。"""
    return [data[i:i + size] for i in range(0, len(data), size)]


def split(data, seed=99):
    """随机块长切分，切点可落在标签中间。"""
    rnd = random.Random(seed)
    out = []
    i = 0
    while i < len(data):
        step = rnd.randrange(1, 9)
        out.append(data[i:i + step])
        i += step
    return out
