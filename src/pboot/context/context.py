"""**上下文容器** ✓（E01 ✓ —— 键值对 ✓ 后写覆盖先写 ✓）。

跨线程传递靠**快照** ✓ —— 捕获 → 恢复 → 结束后还原 ✓（E14/E15 ✓）。
"""

from __future__ import annotations

import secrets
from typing import Any, Callable, Dict, Optional

from .rules import (
    ACCOUNT_ID_KEY,
    CODE_OK,
    MAX_VALUE_LENGTH,
    RENDER_ASSIGN,
    RENDER_SEPARATOR,
    REQUEST_ID_KEY,
    TENANT_ID_KEY,
    is_sensitive_key,
    normalize_key,
    normalize_value,
    parse_bool_strict,
    parse_int_strict,
)


class Scope:
    """**子作用域** ✓（E16 ✓ —— 继承父键 ✓ —— 写入**不影响父** ✓）。"""

    def __init__(self, snapshot: Optional[Dict[str, str]] = None) -> None:
        self._data: Dict[str, str] = dict(snapshot or {})

    def get(self, key: str) -> str:
        """取值 ✓（E06 ✓ —— 不存在返回空串 ✓）。"""
        normalized, code = normalize_key(key)
        if code != CODE_OK:
            return ""
        return self._data.get(normalized, "")

    def set(self, key: str, value: str) -> str:
        """写入 ✓（E09 ✓ —— 覆盖 ✓）。"""
        normalized, code = normalize_key(key)
        if code != CODE_OK:
            return code
        self._data[normalized] = normalize_value(value)
        return CODE_OK

    def render(self) -> str:
        """渲染 ✓（E20 ✓ —— 键**字典序** ✓ —— 敏感键打码 ✓）。"""
        parts = []
        for key in sorted(self._data.keys()):
            value = self._data[key]
            if is_sensitive_key(key):
                from .rules import MASK_PLACEHOLDER

                value = MASK_PLACEHOLDER
            parts.append(key + RENDER_ASSIGN + value)
        return RENDER_SEPARATOR.join(parts)


class Context:
    """**上下文容器** ✓（E01 ✓）。"""

    def __init__(self) -> None:
        self._data: Dict[str, str] = {}

    def set(self, key: str, value: str) -> str:
        """写一个键 ✓（E09 ✓ —— 覆盖 ✓）。"""
        normalized, code = normalize_key(key)
        if code != CODE_OK:
            return code
        self._data[normalized] = normalize_value(value)
        return CODE_OK

    def get(self, key: str) -> str:
        """取值 ✓（E06 ✓ —— **不存在返回空串** ✓ 不报错 ✓）。"""
        normalized, code = normalize_key(key)
        if code != CODE_OK:
            return ""
        return self._data.get(normalized, "")

    def get_or(self, key: str, fallback: str) -> str:
        """取值（带默认值）✓（E07 ✓）。"""
        normalized, code = normalize_key(key)
        if code != CODE_OK:
            return fallback
        return self._data.get(normalized, fallback)

    def get_int(self, key: str, fallback: int) -> int:
        """取值并转 int ✓（E08 ✓ —— **转换失败返回默认值** ✓ 不抛错 ✓）。"""
        normalized, code = normalize_key(key)
        if code != CODE_OK:
            return fallback
        value = parse_int_strict(self._data.get(normalized, ""))
        return fallback if value is None else value

    def get_bool(self, key: str, fallback: bool) -> bool:
        """取值并转 bool ✓（E08 ✓）。"""
        normalized, code = normalize_key(key)
        if code != CODE_OK:
            return fallback
        value = parse_bool_strict(self._data.get(normalized, ""))
        return fallback if value is None else value

    def remove(self, key: str) -> str:
        """删除一个键 ✓（E10 ✓ —— **幂等** ✓）。"""
        normalized, code = normalize_key(key)
        if code != CODE_OK:
            return code
        self._data.pop(normalized, None)
        return CODE_OK

    def clear(self) -> str:
        """清空**全部**键 ✓（E11 ✓）。"""
        self._data.clear()
        return CODE_OK

    def snapshot(self) -> Dict[str, str]:
        """取**不可变快照** ✓（E12 ✓）。"""
        return dict(self._data)

    def restore(self, snapshot: Optional[Dict[str, str]]) -> str:
        """恢复快照 ✓（E13 ✓ —— **整体覆盖** ✓）。"""
        self._data = dict(snapshot or {})
        return CODE_OK

    def request_id(self) -> str:
        """取**请求 ID** ✓（E04 ✓ —— 未设置时**自动生成** ✓）。"""
        value = self._data.get(REQUEST_ID_KEY)
        if value is not None:
            return value
        generated = secrets.token_hex(16)
        self._data[REQUEST_ID_KEY] = generated
        return generated

    def set_request_id(self, request_id: str) -> str:
        """显式设置**请求 ID** ✓（E04 ✓ —— **原样保留** ✓）。"""
        return self.set(REQUEST_ID_KEY, request_id)

    def account_id(self) -> str:
        """取**账户 ID** ✓（E05 ✓）。"""
        return self.get(ACCOUNT_ID_KEY)

    def tenant_id(self) -> str:
        """取**租户 ID** ✓（E05 ✓）。"""
        return self.get(TENANT_ID_KEY)

    def render(self) -> str:
        """渲染**有序键值对列表** ✓（E20 ✓ —— 键**字典序** ✓）。"""
        from .rules import MASK_PLACEHOLDER

        parts = []
        for key in sorted(self._data.keys()):
            value = self._data[key]
            if is_sensitive_key(key):
                value = MASK_PLACEHOLDER
            parts.append(key + RENDER_ASSIGN + value)
        return RENDER_SEPARATOR.join(parts)

    def scope(self) -> Scope:
        """开一个**子作用域** ✓（E16 ✓ —— 继承父键 ✓ —— 写入不影响父 ✓）。"""
        return Scope(self.snapshot())

    def wrap(self, body: Callable[[], Any]) -> Callable[[], Any]:
        """包一个**无参任务** ✓（E14/E15 ✓ —— 异常**继续向上抛** ✓）。"""
        captured = self.snapshot()

        def runner() -> Any:
            before = self.snapshot()
            self.restore(captured)
            try:
                return body()
            finally:
                self.restore(before)

        return runner

    def wrap_err(self, body: Callable[[], Any]) -> Callable[[], Any]:
        """包一个**会抛错的任务** ✓（E14/E15 ✓）。"""
        return self.wrap(body)
