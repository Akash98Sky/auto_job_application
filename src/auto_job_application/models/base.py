from pathlib import Path
from typing import Self

from pydantic import BaseModel
import yaml


class YamlBaseModel(BaseModel):
    """Pydantic BaseModel extension supporting validation directly from YAML files."""

    @classmethod
    def model_validate_yaml(cls, path: str | Path, *, missing_ok: bool = False) -> Self:
        """Loads a YAML file from ``path`` and validates it into an instance of ``cls``."""
        file_path = Path(path)
        if not file_path.is_file():
            if missing_ok:
                return cls()
            raise FileNotFoundError(f"YAML configuration file not found: {file_path}")
        data = yaml.safe_load(file_path.read_text(encoding="utf-8")) or {}
        return cls.model_validate(data)
