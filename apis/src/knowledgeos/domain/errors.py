"""Typed exception hierarchy for KnowledgeOS (never leaks vendor SDK errors)."""


class KnowledgeOSError(Exception):
    """Base error for all KnowledgeOS domain and adapter failures."""


class ConfigurationError(KnowledgeOSError):
    """Raised when provider configuration or environment settings are invalid."""


class NamespaceValidationError(KnowledgeOSError):
    """Raised when a tenant or workspace identifier fails opaque ID rules."""


class ProviderNotConfiguredError(KnowledgeOSError):
    """Raised when an adapter is selected without required credentials/endpoint."""


class IsolationViolationError(KnowledgeOSError):
    """Raised when cross-tenant or cross-workspace data leakage is detected."""


class DeletionVerificationError(KnowledgeOSError):
    """Raised when deleted document data remains retrievable."""


class AdapterTimeoutError(KnowledgeOSError):
    """Raised when an upstream provider or middleware call times out."""


class AuthenticationError(KnowledgeOSError):
    """Raised when credentials or JWT tokens are invalid or expired."""


class AuthorizationError(KnowledgeOSError):
    """Raised when an authenticated user lacks permission for a resource."""


class NotFoundError(KnowledgeOSError):
    """Raised when a requested resource does not exist in authorized scope."""


class ConflictError(KnowledgeOSError):
    """Raised when creating a duplicate unique resource (email, slug, membership)."""
