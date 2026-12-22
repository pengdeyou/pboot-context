"""**纯规则函数** ✓ —— 五语言必须逐字一致 ✓。"""

from __future__ import annotations

# **统一结果码** ✓（E18 ✓ —— 字符串值跨语言完全一致 ✓）。
CODE_OK = "OK"
CODE_INVALID_KEY = "INVALID_KEY"
CODE_KEY_TOO_LONG = "KEY_TOO_LONG"
CODE_INTERNAL = "INTERNAL"

# 键值与渲染上限 ✓（E02/E03/E20 ✓）。
MAX_KEY_LENGTH = 64
MAX_VALUE_LENGTH = 4096
MASK_PLACEHOLDER = "***"
RENDER_SEPARATOR = ", "
RENDER_ASSIGN = "="

# 专用键 ✓（E04/E05 ✓）。
REQUEST_ID_KEY = "request_id"
ACCOUNT_ID_KEY = "account_id"
TENANT_ID_KEY = "tenant_id"

# **敏感键集合** ✓（E19 ✓ —— 判定**不区分大小写** ✓）。
SENSITIVE_KEYS = (
    "password",
    "passwd",
    "pwd",
    "secret",
    "token",
    "apikey",
    "api_key",
    "authorization",
)


def normalize_key(key: str) -> tuple[str, str]:
    """规范化**键** ✓（E02 ✓）。

    参数
    ----
    - key：原始键 ✓

    返回
    ----
    - tuple：规范化后的键与结果码 ✓
    """
    trimmed = key.strip() if key else ""
    if not trimmed:
        return "", CODE_INVALID_KEY
    if len(trimmed.encode("utf-8")) > MAX_KEY_LENGTH:
        return "", CODE_KEY_TOO_LONG
    return trimmed, CODE_OK


def normalize_value(value: str) -> str:
    """规范化**值** ✓（E03 ✓ —— **超限截断** ✓ 不报错 ✓）。"""
    if value is None:
        return ""
    raw = value.encode("utf-8")
    if len(raw) <= MAX_VALUE_LENGTH:
        return value
    # **末尾回退到 UTF-8 字符边界** ✓ —— 不切出半个字符 ✓（E03 ✓）
    end = MAX_VALUE_LENGTH
    while end > 0 and (raw[end] & 0xC0) == 0x80:
        end -= 1
    return raw[:end].decode("utf-8")


def is_sensitive_key(key: str) -> bool:
    """判**键是否敏感** ✓（E19 ✓ —— **不区分大小写** ✓）。"""
    if not key:
        return False
    return key.strip().lower() in SENSITIVE_KEYS


def parse_int_strict(raw: str) -> int | None:
    """解析十进制整数 ✓（E08 ✓ —— **失败返回 None** ✓ 不抛 ✓）。"""
    if raw is None:
        return None
    trimmed = raw.strip()
    if not trimmed:
        return None
    start = 0
    negative = False
    if trimmed[0] in "-+":
        negative = trimmed[0] == "-"
        start = 1
    if start >= len(trimmed):
        return None
    value = 0
    for char in trimmed[start:]:
        if char < "0" or char > "9":
            return None
        value = value * 10 + (ord(char) - ord("0"))
    return -value if negative else value


def parse_bool_strict(raw: str) -> bool | None:
    """解析布尔 ✓（E08 ✓ —— 仅 `true` / `false`（**忽略大小写** ✓）✓）。"""
    if raw is None:
        return None
    lower = raw.strip().lower()
    if lower == "true":
        return True
    if lower == "false":
        return False
    return None
