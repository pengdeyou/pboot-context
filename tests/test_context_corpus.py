"""**CONTEXT 语料对照** ✓（E01~E20 ✓）。"""

from __future__ import annotations

import json
import os
from typing import Any, Dict

import pytest

from pboot.context import (
    ACCOUNT_ID_KEY,
    CODE_INTERNAL,
    CODE_INVALID_KEY,
    CODE_KEY_TOO_LONG,
    CODE_OK,
    Context,
    MASK_PLACEHOLDER,
    MAX_KEY_LENGTH,
    MAX_VALUE_LENGTH,
    RENDER_ASSIGN,
    RENDER_SEPARATOR,
    is_sensitive_key,
)

CORPUS = os.path.join(os.path.dirname(__file__), "..", "testdata", "context_corpus.json")


def corpus() -> Dict[str, Any]:
    """读语料 ✓。"""
    with open(CORPUS, "r", encoding="utf-8") as handle:
        return json.load(handle)


def items(section: str) -> list:
    """取段落 ✓。"""
    return corpus().get(section, [])


def filled(item: Dict[str, Any]) -> Context:
    """造**预填**上下文 ✓。"""
    context = Context()
    for entry in item.get("entries", []):
        context.set(entry["key"], entry["value"])
    return context


def value_of(item: Dict[str, Any]) -> str:
    """取语料里的**值** ✓ —— 支持重复字符构造 ✓。"""
    if "value" in item:
        return item["value"]
    return item.get("repeat_char", "") * max(int(item.get("repeat_count", 0)), 0)


def test_corpus_key() -> None:
    """核对**键规范** ✓（E02/E18 ✓）。"""
    for item in items("key_cases"):
        item_id = item["id"]
        key, code = __import__("pboot.context", fromlist=["normalize_key"]).normalize_key(item["key"])
        assert code == item["expect_code"], item_id + " 码"
        if "expect_key" in item:
            assert key == item["expect_key"], item_id + " 键"


def test_corpus_value() -> None:
    """核对**值规范** ✓（E03 ✓）。"""
    for item in items("value_cases"):
        item_id = item["id"]
        context = Context()
        assert context.set(item["key"], value_of(item)) == item["expect_code"], item_id + " 码"
        got = context.get(item["key"])
        if "expect_value" in item:
            assert got == item["expect_value"], item_id + " 值"
        if "expect_value_length" in item:
            assert len(got.encode("utf-8")) == item["expect_value_length"], item_id + " 值长度"


def test_corpus_get() -> None:
    """核对**取值与类型转换** ✓（E05/E06/E07/E08/E17 ✓）。"""
    for item in items("get_cases"):
        item_id = item["id"]
        context = filled(item)
        kind = item.get("kind", "")
        if kind == "int":
            assert context.get_int(item["key"], int(item["default_value"])) == int(
                item["expect_value"]
            ), item_id + " int"
        elif kind == "bool":
            fallback = item["default_value"] == "true"
            assert context.get_bool(item["key"], fallback) == (item["expect_value"] == "true"), item_id + " bool"
        elif "default_value" in item:
            assert context.get_or(item["key"], item["default_value"]) == item["expect_value"], item_id + " 默认值"
        elif "expect_value" in item:
            assert context.get(item["key"]) == item["expect_value"], item_id + " 值"
        if "expect_account" in item:
            assert context.account_id() == item["expect_account"], item_id + " 账户"
        if "expect_tenant" in item:
            assert context.tenant_id() == item["expect_tenant"], item_id + " 租户"


def test_corpus_op() -> None:
    """核对**写删清** ✓（E09/E10/E11 ✓）。"""
    for item in items("op_cases"):
        item_id = item["id"]
        context = filled(item)
        if item_id.startswith("e09_"):
            assert context.set(item["key"], item.get("value", "")) == item["expect_code"], item_id + " 写码"
            if "expect_value" in item:
                assert context.get(item["key"]) == item["expect_value"], item_id + " 值"
        elif item_id.startswith("e10_"):
            assert context.remove(item["key"]) == item["expect_code"], item_id + " 删码"
            if "expect_value" in item:
                assert context.get(item["key"]) == item["expect_value"], item_id + " 删后值"
        else:
            assert context.clear() == item["expect_code"], item_id + " 清码"
            if "expect_value" in item:
                assert context.get("a") == item["expect_value"], item_id + " 清后值"


def test_corpus_snapshot() -> None:
    """核对**快照 / 恢复 / 子作用域** ✓（E12/E13/E16 ✓）。"""
    for item in items("snapshot_cases"):
        item_id = item["id"]
        context = filled(item)
        if item_id.startswith("e12_"):
            snapshot = context.snapshot()
            context.set(item["mutate_key"], item["mutate_value"])
            assert snapshot.get(item["mutate_key"], "") == item["expect_snapshot_value"], item_id + " 快照"
        elif item_id.startswith("e13_"):
            restore = {entry["key"]: entry["value"] for entry in item.get("snapshot_entries", [])}
            context.restore(restore)
            assert context.render() == item["expect_render"], item_id + " 恢复"
        else:
            scope = context.scope()
            if "expect_scope_value" in item:
                assert scope.get(item.get("scope_key", "")) == item["expect_scope_value"], item_id + " 子作用域继承"
            if "scope_value" in item:
                scope.set(item["scope_key"], item["scope_value"])
            if "expect_parent_value" in item:
                assert context.get(item["scope_key"]) == item["expect_parent_value"], item_id + " 父作用域"


def test_corpus_wrap() -> None:
    """核对**跨线程包装** ✓（E14/E15 ✓）。"""
    for item in items("wrap_cases"):
        item_id = item["id"]
        context = filled(item)
        body_value = {"value": ""}
        body_error = bool(item.get("body_error", False))
        body_key = item.get("body_key", "")

        def body() -> None:
            body_value["value"] = context.get(body_key)
            if body_key and item.get("body_value"):
                context.set(body_key, item["body_value"])
            if body_error:
                raise RuntimeError("boom")

        wrapped = context.wrap_err(body)
        # **快照在构造时捕获** ✓（E14 ✓）
        mutation = item.get("mutate_after_capture")
        if mutation:
            context.set(mutation["key"], mutation["value"])
        thrown = False
        try:
            wrapped()
        except RuntimeError:
            thrown = True
        if body_error:
            assert thrown, item_id + " 异常应向上抛"
        if "expect_body_value" in item:
            assert body_value["value"] == item["expect_body_value"], item_id + " 主体取值"
        if "expect_after_value" in item:
            assert context.get(body_key) == item["expect_after_value"], item_id + " 事后取值"


def test_corpus_render() -> None:
    """核对**渲染与脱敏** ✓（E19/E20 ✓）。"""
    for item in items("render_cases"):
        item_id = item["id"]
        context = filled(item)
        assert context.render() == item["expect_render"], item_id + " 渲染"


def test_corpus_request_id() -> None:
    """核对**请求 ID** ✓（E04 ✓）。"""
    for item in items("request_id_cases"):
        item_id = item["id"]
        context = Context()
        if item.get("request_id"):
            context.set_request_id(item["request_id"])
            assert context.request_id() == item["request_id"], item_id + " 请求 ID"
            continue
        first = context.request_id()
        if "expect_length" in item:
            assert len(first) == item["expect_length"], item_id + " 长度"
        if item.get("expect_hex"):
            assert all(char in "0123456789abcdef" for char in first), item_id + " 必须小写十六进制"
        if "expect_unique_count" in item:
            seen = {first}
            for _ in range(1, int(item["expect_unique_count"])):
                value = Context().request_id()
                assert value not in seen, item_id + " 请求 ID 应互不相同"
                seen.add(value)


def test_corpus_defaults() -> None:
    """核对**默认值与常量** ✓（E02/E03/E18/E20 ✓）。"""
    node = corpus()["defaults_case"]
    assert node["max_key_length"] == MAX_KEY_LENGTH, "键长度上限"
    assert node["max_value_length"] == MAX_VALUE_LENGTH, "值长度上限"
    assert node["mask_placeholder"] == MASK_PLACEHOLDER, "打码占位"
    assert node["render_separator"] == RENDER_SEPARATOR, "渲染分隔符"
    assert node["render_assign"] == RENDER_ASSIGN, "渲染赋值符"
    codes = [CODE_OK, CODE_INVALID_KEY, CODE_KEY_TOO_LONG, CODE_INTERNAL]
    for code in node["expect_codes"]:
        assert code in codes, "缺错误码"
    for key in node["expect_sensitive_keys"]:
        assert is_sensitive_key(key), "应判为敏感"
