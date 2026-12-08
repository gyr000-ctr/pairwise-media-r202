
"""流式 XML 片段解析。

状态机一次只保留“当前元素名”这一小段已接收但尚未成事件的字节；正文、
属性值、注释、CDATA、PI 与 DOCTYPE 内部内容全部边读边丢，不进入缓冲。
因此任意切分（包括逐字节切分）都只是把同一状态机的输入拆开，事件序列
与整段解析完全一致，且扫描次数为每字节一次。
"""

_STATS = {"passes": 0, "peak": 0}


def reset_stats():
    _STATS["passes"] = 0
    _STATS["peak"] = 0


def stats():
    return dict(_STATS)


# --- 状态 ---------------------------------------------------------------

_DATA = 0          # 元素之间的文本（正文不保留）
_LT = 1            # 刚读到 '<'
_START_NAME = 2    # 起始标签名
_START_ATTR = 3    # 起始标签内、两个属性之间
_ATTR_NAME = 4
_ATTR_AFTER_NAME = 5
_ATTR_VALUE = 6    # 等号之后、引号之前
_ATTR_DQ = 7       # 双引号属性值内部
_ATTR_SQ = 8       # 单引号属性值内部
_SELF_CLOSING = 9  # '/' 之后等待 '>'
_END_OPEN = 10     # '</' 之后
_END_NAME = 11
_END_TAIL = 12

_BANG = 20
_COMMENT_START = 21
_COMMENT = 22
_COMMENT_DASH = 23
_COMMENT_DDASH = 24
_CDATA_HEAD = 25
_CDATA = 26
_CDATA_1 = 27
_CDATA_2 = 28
_PI = 29
_PI_QMARK = 30
_DOCTYPE_HEAD = 31
_DOCTYPE_OUT = 32
_DOCTYPE_DQ = 33
_DOCTYPE_SQ = 34
_DOCTYPE_SUB = 35
_DOCTYPE_SUB_DQ = 36
_DOCTYPE_SUB_SQ = 37

_WS = frozenset((0x20, 0x09, 0x0A, 0x0D))
_CDATA_PREFIX = b"CDATA["
_DOCTYPE_SUFFIX = b"OCTYPE"


def _is_name_start(b):
    return (0x41 <= b <= 0x5A or 0x61 <= b <= 0x7A
            or b == 0x5F or b == 0x3A or b >= 0x80)


def _is_name_char(b):
    return (_is_name_start(b) or 0x30 <= b <= 0x39
            or b == 0x2D or b == 0x2E)


class _Parser(object):
    __slots__ = ("state", "name", "prog", "depth", "events")

    def __init__(self):
        self.state = _DATA
        self.name = bytearray()
        self.prog = 0
        self.depth = 0
        self.events = []

    def _add_name_byte(self, b):
        self.name.append(b)
        n = len(self.name)
        if n > _STATS["peak"]:
            _STATS["peak"] = n

    def _emit(self, kind):
        try:
            name = self.name.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError("元素名不是合法的 UTF-8")
        self.events.append((kind, name))
        self.name = bytearray()

    def _bad(self, b):
        raise ValueError("XML 语法错误，字节 0x%02x 处状态 %d" % (b, self.state))

    def feed(self, b):
        s = self.state

        if s == _LT:
            if b == 0x21:                      # '!'
                self.state = _BANG
            elif b == 0x3F:                    # '?'
                self.state = _PI
            elif b == 0x2F:                    # '/'
                self.state = _END_OPEN
            elif _is_name_start(b):
                self.name = bytearray((b,))
                if len(self.name) > _STATS["peak"]:
                    _STATS["peak"] = 1
                self.state = _START_NAME
            else:
                self._bad(b)

        elif s == _START_NAME:
            if _is_name_char(b):
                self._add_name_byte(b)
            elif b in _WS:
                self.state = _START_ATTR
            elif b == 0x2F:
                self.state = _SELF_CLOSING
            elif b == 0x3E:
                self._emit("start")
                self.state = _DATA
            else:
                self._bad(b)

        elif s == _START_ATTR:
            if b in _WS:
                pass
            elif _is_name_start(b):
                self.state = _ATTR_NAME
            elif b == 0x2F:
                self.state = _SELF_CLOSING
            elif b == 0x3E:
                self._emit("start")
                self.state = _DATA
            else:
                self._bad(b)

        elif s == _ATTR_NAME:
            if _is_name_char(b):
                pass
            elif b in _WS:
                self.state = _ATTR_AFTER_NAME
            elif b == 0x3D:                    # '='
                self.state = _ATTR_VALUE
            elif b == 0x2F:
                self.state = _SELF_CLOSING
            elif b == 0x3E:
                self._emit("start")
                self.state = _DATA
            else:
                self._bad(b)

        elif s == _ATTR_AFTER_NAME:
            if b in _WS:
                pass
            elif b == 0x3D:
                self.state = _ATTR_VALUE
            elif _is_name_start(b):
                self.state = _ATTR_NAME
            elif b == 0x2F:
                self.state = _SELF_CLOSING
            elif b == 0x3E:
                self._emit("start")
                self.state = _DATA
            else:
                self._bad(b)

        elif s == _ATTR_VALUE:
            if b in _WS:
                pass
            elif b == 0x22:
                self.state = _ATTR_DQ
            elif b == 0x27:
                self.state = _ATTR_SQ
            else:
                self._bad(b)

        elif s == _ATTR_DQ:
            if b == 0x22:
                self.state = _START_ATTR

        elif s == _ATTR_SQ:
            if b == 0x27:
                self.state = _START_ATTR

        elif s == _SELF_CLOSING:
            if b == 0x3E:
                self._emit("empty")
                self.state = _DATA
            elif b in _WS:
                pass
            else:
                self._bad(b)

        elif s == _END_OPEN:
            if _is_name_start(b):
                self.name = bytearray((b,))
                if len(self.name) > _STATS["peak"]:
                    _STATS["peak"] = 1
                self.state = _END_NAME
            else:
                self._bad(b)

        elif s == _END_NAME:
            if _is_name_char(b):
                self._add_name_byte(b)
            elif b in _WS:
                self.state = _END_TAIL
            elif b == 0x3E:
                self._emit("end")
                self.state = _DATA
            else:
                self._bad(b)

        elif s == _END_TAIL:
            if b == 0x3E:
                self._emit("end")
                self.state = _DATA
            elif b not in _WS:
                self._bad(b)

        elif s == _BANG:
            if b == 0x2D:                      # '-'
                self.state = _COMMENT_START
            elif b == 0x5B:                    # '['
                self.prog = 0
                self.state = _CDATA_HEAD
            elif b in (0x44, 0x64):            # 'D' / 'd'
                self.prog = 0
                self.state = _DOCTYPE_HEAD
            else:
                self._bad(b)

        elif s == _COMMENT_START:
            if b == 0x2D:
                self.state = _COMMENT
            else:
                self._bad(b)

        elif s == _COMMENT:
            if b == 0x2D:
                self.state = _COMMENT_DASH

        elif s == _COMMENT_DASH:
            if b == 0x2D:
                self.state = _COMMENT_DDASH
            else:
                self.state = _COMMENT

        elif s == _COMMENT_DDASH:
            if b == 0x3E:
                self.state = _DATA
            elif b != 0x2D:
                self.state = _COMMENT

        elif s == _CDATA_HEAD:
            if b == _CDATA_PREFIX[self.prog]:
                self.prog += 1
                if self.prog == len(_CDATA_PREFIX):
                    self.state = _CDATA
            else:
                self._bad(b)

        elif s == _CDATA:
            if b == 0x5D:                      # ']'
                self.state = _CDATA_1

        elif s == _CDATA_1:
            if b == 0x5D:
                self.state = _CDATA_2
            else:
                self.state = _CDATA

        elif s == _CDATA_2:
            if b == 0x3E:
                self.state = _DATA
            elif b != 0x5D:
                self.state = _CDATA

        elif s == _PI:
            if b == 0x3F:                      # '?'
                self.state = _PI_QMARK

        elif s == _PI_QMARK:
            if b == 0x3E:
                self.state = _DATA
            elif b != 0x3F:
                self.state = _PI

        elif s == _DOCTYPE_HEAD:
            exp = _DOCTYPE_SUFFIX[self.prog]
            if b == exp or b == (exp + 0x20) or b == (exp - 0x20):
                self.prog += 1
                if self.prog == len(_DOCTYPE_SUFFIX):
                    self.state = _DOCTYPE_OUT
            else:
                self._bad(b)

        elif s == _DOCTYPE_OUT:
            if b == 0x22:
                self.state = _DOCTYPE_DQ
            elif b == 0x27:
                self.state = _DOCTYPE_SQ
            elif b == 0x5B:
                self.depth = 1
                self.state = _DOCTYPE_SUB
            elif b == 0x3E:
                self.state = _DATA

        elif s == _DOCTYPE_DQ:
            if b == 0x22:
                self.state = _DOCTYPE_OUT

        elif s == _DOCTYPE_SQ:
            if b == 0x27:
                self.state = _DOCTYPE_OUT

        elif s == _DOCTYPE_SUB:
            if b == 0x22:
                self.state = _DOCTYPE_SUB_DQ
            elif b == 0x27:
                self.state = _DOCTYPE_SUB_SQ
            elif b == 0x5B:
                self.depth += 1
            elif b == 0x5D:
                self.depth -= 1
                if self.depth == 0:
                    self.state = _DOCTYPE_OUT

        elif s == _DOCTYPE_SUB_DQ:
            if b == 0x22:
                self.state = _DOCTYPE_SUB

        elif s == _DOCTYPE_SUB_SQ:
            if b == 0x27:
                self.state = _DOCTYPE_SUB

        else:
            raise ValueError("内部状态损坏: %d" % s)

    def finish(self):
        if self.state != _DATA:
            raise ValueError("输入在标签/结构中途结束（state=%d）" % self.state)


def parse_chunks(chunks):
    """chunks: 任意块长的字节片段序列。

    返回事件列表 [(kind, name)]，kind 取 "start"/"end"/"empty"。
    stats() 的 passes 报累计扫描字节数，peak 报未解析缓冲的峰值字节数。
    """
    parser = _Parser()
    for chunk in chunks:
        if not isinstance(chunk, (bytes, bytearray)):
            chunk = bytes(chunk)
        n = len(chunk)
        i = 0
        while i < n:
            if parser.state == _DATA:
                j = chunk.find(b"<", i)
                if j < 0:
                    _STATS["passes"] += n - i
                    break
                # 文本正文边读边丢，只计数，不进入任何缓冲。
                _STATS["passes"] += j - i + 1
                i = j + 1
                parser.state = _LT
            else:
                b = chunk[i]
                i += 1
                _STATS["passes"] += 1
                parser.feed(b)
    parser.finish()
    return parser.events
