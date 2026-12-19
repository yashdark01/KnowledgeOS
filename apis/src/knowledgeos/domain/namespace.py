"""Opaque tenant/workspace namespace builder and validator.

Security rule (PRD §7.4 & §10): never use raw workspace names or slugs as
storage/isolation boundaries. Only validated opaque IDs are allowed.
"""

from __future__ import annotations

import re

from knowledgeos.domain.errors import NamespaceValidationError

_OPAQUE_ID_RE = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")
_SEPARATOR = "__"
_MAX_NAMESPACE_LEN = 63  # Safe for PostgreSQL identifier & Neo4j label limits


def validate_opaque_id(value: str, *, kind: str) -> str:
    """Validate that an ID is lowercase alphanumeric with single underscores only."""
    if not value or not isinstance(value, str):
        raise NamespaceValidationError(f"{kind} must be a non-empty string.")
    if _SEPARATOR in value:
        raise NamespaceValidationError(f"{kind} must not contain '{_SEPARATOR}'.")
    if not _OPAQUE_ID_RE.fullmatch(value):
        raise NamespaceValidationError(
            f"{kind} '{value}' must match lowercase alphanumeric/underscore pattern."
        )
    return value


def build_workspace_namespace(tenant_id: str, workspace_id: str) -> str:
    """Build a deterministic, collision-resistant workspace namespace."""
    clean_tenant = validate_opaque_id(tenant_id, kind="tenant_id")
    clean_workspace = validate_opaque_id(workspace_id, kind="workspace_id")
    namespace = f"{clean_tenant}{_SEPARATOR}{clean_workspace}"
    if len(namespace) > _MAX_NAMESPACE_LEN:
        raise NamespaceValidationError(
            f"Namespace '{namespace}' exceeds {_MAX_NAMESPACE_LEN} characters."
        )
    return namespace


def build_cache_key(tenant_id: str, workspace_id: str, query_hash: str) -> str:
    """Build a tenant- and workspace-scoped cache key (PRD §10.2)."""
    ns = build_workspace_namespace(tenant_id, workspace_id)
    if not query_hash or ":" in query_hash or " " in query_hash:
        raise NamespaceValidationError(
            "query_hash must be a non-empty token without colons/spaces."
        )
    return f"kos:{ns}:query:{query_hash}"
