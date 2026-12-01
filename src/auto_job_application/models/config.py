from pydantic import BaseModel, Field


class DataConfig(BaseModel):
    """Directory paths for applicant knowledge base and resumes."""

    knowledge_base_dir: str = "user_data/knowledge_base"
    resumes_dir: str = "user_data/resumes"


class BrowserConfig(BaseModel):
    """Browser executable, profile, and concurrency settings."""

    executable_path: str = "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe"
    user_data_dir: str = "./profile"
    profile_dir: str = "Default"
    tenant_id: str = "main"
    max_tabs: int = Field(default=1, ge=1)


class GroqConfig(BaseModel):
    """Groq API and model configuration."""

    base_url: str = "https://api.groq.com/openai/v1"
    api_key: str = ""
    browser_model: str = "qwen/qwen3.8-27b"
    resume_model: str = "llama-3.1-8b-instant"
    mem0_llm_model: str = "openai/gpt-oss-120b"


class CohereConfig(BaseModel):
    """Cohere API and model configuration."""

    base_url: str = "https://api.cohere.ai/compatibility/v1/"
    api_key: str = ""
    browser_model: str = "command-a-plus-05-2026"
    mem0_embed_model: str = "embed-v4.0"
    mem0_rerank_model: str = "rerank-v4.0-fast"
    mem0_llm_model: str = "command-a-plus-05-2026"


class NvidiaConfig(BaseModel):
    """Nvidia AI Endpoints configuration."""

    base_url: str = "https://integrate.api.nvidia.com/v1/"
    api_key: str = ""
    browser_model: str = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"


class LLMConfig(BaseModel):
    """Grouped LLM provider configurations."""

    groq: GroqConfig = Field(default_factory=GroqConfig)
    cohere: CohereConfig = Field(default_factory=CohereConfig)
    nvidia: NvidiaConfig = Field(default_factory=NvidiaConfig)


class AppConfig(BaseModel):
    """Root application configuration model."""

    data: DataConfig = Field(default_factory=DataConfig)
    browser: BrowserConfig = Field(default_factory=BrowserConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)

    def validate_api_keys(self, raise_on_error: bool = True) -> bool:
        """Validates that all essential API keys are present and non-empty."""
        missing_keys: list[str] = []
        if not self.llm.nvidia.api_key:
            missing_keys.append("NVIDIA_API_KEY")
        if not self.llm.groq.api_key:
            missing_keys.append("GROQ_API_KEY")
        if not self.llm.cohere.api_key:
            missing_keys.append("COHERE_API_KEY")

        if missing_keys:
            msg = (
                "Configuration validation failed! The following required environment variables "
                f"are missing or empty: {', '.join(missing_keys)}. "
                "Please configure them in your .env file or environment."
            )
            if raise_on_error:
                raise ValueError(msg)
            return False
        return True
