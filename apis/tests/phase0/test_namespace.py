"""Tests for opaque tenant/workspace namespaces and scoped cache keys."""

from __future__ import annotations

import pytest

from knowledgeos.domain.errors import NamespaceValidationError
from knowledgeos.domain.namespace import build_cache_key, build_workspace_namespace


def test_valid_namespace_and_cache_key() -> None:
    ns = build_workspace_namespace("ten_alpha", "wsp_hr_01")
    assert ns == "ten_alpha__wsp_hr_01"
    key = build_cache_key("ten_alpha", "wsp_hr_01", "abc123")
    assert key == "kos:ten_alpha__wsp_hr_01:query:abc123"


@pytest.mark.parametrize(
    ("tenant_id", "workspace_id"),
    [
        ("", "wsp_hr"),
        ("ten_alpha", ""),
        ("Ten-Alpha", "wsp_hr"),
        ("ten__alpha", "wsp_hr"),
        ("ten_alpha", "../etc"),
        ("a" * 40, "b" * 30),
    ],
)
def test_invalid_namespace_rejected(tenant_id: str, workspace_id: str) -> None:
    with pytest.raises(NamespaceValidationError):
        build_workspace_namespace(tenant_id, workspace_id)
