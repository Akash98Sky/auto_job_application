import os
from pathlib import Path
from typing import Any

from mem0 import Memory
from mem0.configs.base import (
    EmbedderConfig,
    LlmConfig,
    MemoryConfig,
    RerankerConfig,
    VectorStoreConfig,
)

from ..models.config import DataConfig, LLMConfig
from .logger import LoggerService


class KnowledgeBaseService:
    """Manages mem0 + Qdrant vector storage, document ingestion, and lock cleanup."""

    def __init__(
        self,
        data_config: DataConfig | None = None,
        llm_config: LLMConfig | None = None,
        data_dir: str | Path | None = None,
        logger_service: LoggerService = LoggerService(),
    ) -> None:
        self.data_config = data_config or DataConfig()
        self.llm_config = llm_config or LLMConfig()
        self.logger = logger_service.get_logger(self.__class__.__name__)
        self.data_dir = Path(data_dir or self.data_config.knowledge_base_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        qdrant_path = str(self.data_dir / "qdrant")
        history_db = str(self.data_dir / "memory_history.db")

        mem0_llm_config = self._resolve_openai_config("mem0_llm")
        mem0_embed_config = self._resolve_openai_config("mem0_embed")
        mem0_rerank_purpose = self.llm_config.purposes["mem0_rerank"]
        rerank_provider = self.llm_config.providers.get(mem0_rerank_purpose.provider)
        rerank_api_key = (rerank_provider.api_key if rerank_provider else "") or os.getenv(
            "COHERE_API_KEY"
        )
        rerank_config: dict[str, Any] = {"model": mem0_rerank_purpose.model}
        if rerank_api_key:
            rerank_config["api_key"] = rerank_api_key

        config = MemoryConfig(
            history_db_path=history_db,
            vector_store=VectorStoreConfig(
                provider="qdrant",
                config={
                    "embedding_model_dims": 1536,
                    "path": qdrant_path,
                },
            ),
            llm=LlmConfig(
                provider="openai",
                config=mem0_llm_config,
            ),
            embedder=EmbedderConfig(
                provider="openai",
                config=mem0_embed_config,
            ),
            reranker=RerankerConfig(
                provider=mem0_rerank_purpose.provider,
                config=rerank_config,
            ),
        )
        self.memory = Memory(config=config)

    def _resolve_openai_config(self, purpose_name: str) -> dict[str, Any]:
        """Builds an OpenAI-compatible mem0 config dict for ``purpose_name``."""
        purpose = self.llm_config.purposes[purpose_name]
        provider = self.llm_config.providers[purpose.provider]
        api_key = provider.api_key or (
            os.getenv("COHERE_API_KEY") if purpose.provider == "cohere" else None
        )
        cfg: dict[str, Any] = {
            "model": purpose.model,
            "openai_base_url": provider.base_url,
        }
        if api_key:
            cfg["api_key"] = api_key
        return cfg

    def load_from_directory(self) -> None:
        """Loads all ``.txt`` and ``.md`` files in ``data_dir`` into mem0 under ``applicant``."""
        self.logger.info(f"Loading knowledge base documents from {self.data_dir}...")
        for file_path in self.data_dir.glob("*.*"):
            if file_path.suffix in [".txt", ".md"]:
                try:
                    with open(file_path, encoding="utf-8") as f:
                        content = f.read()
                        self.memory.add(
                            content,
                            user_id="applicant",
                            metadata={"source": file_path.name},
                        )
                        self.logger.info(f"Successfully loaded: {file_path.name}")
                except Exception as e:
                    self.logger.error(f"Failed to load {file_path.name}: {e}")

    def search(self, question: str, limit: int = 5) -> list[Any]:
        """Searches mem0 vector store for applicant facts matching ``question``."""
        results = self.memory.search(
            question, filters={"user_id": "applicant"}, limit=limit
        )
        return list(results) if results else []

    async def close(self) -> None:
        """Releases local Qdrant flock file locks and closes the vector store client."""
        self.logger.info("Closing KnowledgeBaseService database connections...")
        try:
            if hasattr(self, "memory") and hasattr(self.memory, "vector_store"):
                vs = self.memory.vector_store
                if hasattr(vs, "client") and vs.client is not None:
                    client = vs.client
                    if hasattr(client, "_client") and client._client is not None:
                        local_client = client._client
                        if (
                            hasattr(local_client, "_flock_file")
                            and local_client._flock_file is not None
                        ):
                            try:
                                import portalocker

                                portalocker.unlock(local_client._flock_file)
                            except Exception:
                                pass
                            local_client._flock_file.close()
                            local_client._flock_file = None
                            self.logger.debug("Released local Qdrant flock file lock successfully.")
                    if hasattr(client, "close"):
                        client.close()
        except Exception as e:
            self.logger.warning(f"Error while releasing Qdrant connection: {e}")
