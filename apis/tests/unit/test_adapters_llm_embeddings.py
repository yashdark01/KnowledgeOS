"""Unit tests for LLM & Embedding adapters (stub + LiteLLM + direct guards)."""

from __future__ import annotations

import httpx
import pytest

from knowledgeos.adapters.embeddings.azure_openai import AzureOpenAIEmbeddings
from knowledgeos.adapters.embeddings.litellm_gateway import LiteLLMGatewayEmbeddings
from knowledgeos.adapters.embeddings.openai_emb import OpenAIEmbeddings
from knowledgeos.adapters.embeddings.stub import StubEmbeddings
from knowledgeos.adapters.llm.azure_openai import AzureOpenAILLM
from knowledgeos.adapters.llm.litellm_gateway import LiteLLMGatewayLLM
from knowledgeos.adapters.llm.openai_llm import OpenAILLM
from knowledgeos.adapters.llm.stub import StubLLM
from knowledgeos.domain.errors import ProviderNotConfiguredError


async def test_stub_llm_and_embeddings_deterministic() -> None:
    llm = StubLLM()
    out1 = await llm.generate("hello world")
    out2 = await llm.generate("hello world")
    assert out1 == out2 and len(out1) > 0

    emb = StubEmbeddings(dimension=16)
    v1 = await emb.embed(["alpha", "beta"])
    v2 = await emb.embed(["alpha", "beta"])
    assert len(v1) == 2 and len(v1[0]) == 16
    assert v1 == v2


async def test_litellm_gateway_llm_and_embeddings_mock_transport() -> None:
    def llm_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("authorization") == "Bearer gw-key"
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "gateway-ok"}}]},
        )

    llm = LiteLLMGatewayLLM(base_url="http://litellm:4000", api_key="gw-key", model="kos-chat-free")
    llm._client = httpx.AsyncClient(
        base_url="http://litellm:4000",
        headers={"Authorization": "Bearer gw-key"},
        transport=httpx.MockTransport(llm_handler),
    )
    assert await llm.generate("hi") == "gateway-ok"
    await llm.aclose()

    def emb_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"data": [{"embedding": [0.1, 0.2, 0.3], "index": 0}]},
        )

    emb = LiteLLMGatewayEmbeddings(
        base_url="http://litellm:4000", api_key="gw-key", model="kos-embed-free"
    )
    emb._client = httpx.AsyncClient(
        base_url="http://litellm:4000",
        headers={"Authorization": "Bearer gw-key"},
        transport=httpx.MockTransport(emb_handler),
    )
    vecs = await emb.embed(["text"])
    assert vecs == [[0.1, 0.2, 0.3]]
    await emb.aclose()


def test_direct_provider_missing_key_guards() -> None:
    with pytest.raises(ProviderNotConfiguredError):
        OpenAILLM(api_key="", model="gpt-4o-mini")
    with pytest.raises(ProviderNotConfiguredError):
        OpenAIEmbeddings(api_key="", model="text-embedding-3-small")
    with pytest.raises(ProviderNotConfiguredError):
        AzureOpenAILLM(endpoint="", api_key="", api_version="2024-08-01-preview", deployment="")
    with pytest.raises(ProviderNotConfiguredError):
        AzureOpenAIEmbeddings(
            endpoint="", api_key="", api_version="2024-08-01-preview", deployment=""
        )
