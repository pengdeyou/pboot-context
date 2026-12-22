"""跨语言请求上下文的**统一抽象** ✓。

语义基准：家族规范 `gboot-core/docs/CONTEXT-BEHAVIOR.md`（E01~E20 ✓）。
"""

from .context import Context, Scope
from .rules import (
    ACCOUNT_ID_KEY,
    CODE_INTERNAL,
    CODE_INVALID_KEY,
    CODE_KEY_TOO_LONG,
    CODE_OK,
    MASK_PLACEHOLDER,
    MAX_KEY_LENGTH,
    MAX_VALUE_LENGTH,
    RENDER_ASSIGN,
    RENDER_SEPARATOR,
    REQUEST_ID_KEY,
    SENSITIVE_KEYS,
    TENANT_ID_KEY,
    is_sensitive_key,
    normalize_key,
    normalize_value,
    parse_bool_strict,
    parse_int_strict,
)

__all__ = [
    "ACCOUNT_ID_KEY",
    "CODE_INTERNAL",
    "CODE_INVALID_KEY",
    "CODE_KEY_TOO_LONG",
    "CODE_OK",
    "MASK_PLACEHOLDER",
    "MAX_KEY_LENGTH",
    "MAX_VALUE_LENGTH",
    "RENDER_ASSIGN",
    "RENDER_SEPARATOR",
    "REQUEST_ID_KEY",
    "SENSITIVE_KEYS",
    "TENANT_ID_KEY",
    "Context",
    "Scope",
    "is_sensitive_key",
    "normalize_key",
    "normalize_value",
    "parse_bool_strict",
    "parse_int_strict",
]
