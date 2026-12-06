import hashlib
from pathlib import Path
from typing import Dict

PROMPTS_DIR = Path(__file__).resolve().parent


class PromptRegistry:
    def __init__(self, version: str = "v1"):
        self.version = version
        self._cache: Dict[str, dict] = {}

    def get_prompt(self, agent_name: str) -> dict:
        key = f"{self.version}:{agent_name}"
        if key in self._cache:
            return self._cache[key]

        prompt_path = PROMPTS_DIR / self.version / f"{agent_name}.txt"
        if not prompt_path.exists():
            raise FileNotFoundError(f"Prompt not found: {prompt_path}")

        content = prompt_path.read_text(encoding="utf-8")
        template_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]
        entry = {
            "agent_name": agent_name,
            "version": self.version,
            "content": content,
            "template_hash": template_hash,
        }
        self._cache[key] = entry
        return entry


prompt_registry = PromptRegistry(version="v1")
