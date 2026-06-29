"""
Configuration management for interview-pipeline.

Reads from:
    1. ~/.interview-pipeline/config.yaml  (user config)
    2. Environment variables               (override)
    3. CLI arguments                       (override)

Example config.yaml:

    whisper:
      model: medium          # tiny/base/small/medium/large-v3
      device: auto           # auto/cuda/cpu
      language: zh

    llm:
      provider: openai       # openai/deepseek/ollama
      api_key: ${OPENAI_API_KEY}
      base_url: https://api.openai.com/v1
      model: gpt-4o-mini

    obsidian:
      vault_path: ~/Documents/Obsidian Vault
      output_dir: 03-职业规划

    output:
      save_audio: true
      save_transcript_json: true
      save_transcript_txt: true
"""

import os
import yaml
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional


CONFIG_DIR = Path.home() / ".interview-pipeline"
CONFIG_FILE = CONFIG_DIR / "config.yaml"

DEFAULT_CONFIG = {
    "whisper": {
        "model": "medium",
        "device": "auto",
        "language": "zh",
        "beam_size": 5,
    },
    "llm": {
        "provider": "openai",
        "api_key": "",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
    },
    "obsidian": {
        "vault_path": "",
        "output_dir": "",
    },
    "output": {
        "save_audio": True,
        "save_transcript_json": True,
        "save_transcript_txt": True,
    },
}


@dataclass
class WhisperConfig:
    model: str = "medium"
    device: str = "auto"
    language: str = "zh"
    beam_size: int = 5


@dataclass
class LLMConfig:
    provider: str = "openai"
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"


@dataclass
class ObsidianConfig:
    vault_path: str = ""
    output_dir: str = ""


@dataclass
class OutputConfig:
    save_audio: bool = True
    save_transcript_json: bool = True
    save_transcript_txt: bool = True


@dataclass
class Config:
    whisper: WhisperConfig = field(default_factory=WhisperConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    obsidian: ObsidianConfig = field(default_factory=ObsidianConfig)
    output: OutputConfig = field(default_factory=OutputConfig)


def _expand_env(value: str) -> str:
    """Expand ${VAR} references in config values."""
    import re
    def replacer(match):
        var = match.group(1)
        return os.environ.get(var, "")
    return re.sub(r'\$\{(\w+)\}', replacer, value)


def load_config(config_path: Optional[str] = None) -> Config:
    """Load configuration from file + env vars, returning a Config object."""
    cfg_dict = DEFAULT_CONFIG.copy()

    # Load user config file
    path = Path(config_path) if config_path else CONFIG_FILE
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            user_cfg = yaml.safe_load(f) or {}
        _deep_merge(cfg_dict, user_cfg)

    # Expand env vars in string values
    _expand_env_vars(cfg_dict)

    return Config(
        whisper=WhisperConfig(**cfg_dict["whisper"]),
        llm=LLMConfig(**cfg_dict["llm"]),
        obsidian=ObsidianConfig(**cfg_dict["obsidian"]),
        output=OutputConfig(**cfg_dict["output"]),
    )


def save_default_config() -> Path:
    """Write default config to ~/.interview-pipeline/config.yaml."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        yaml.dump(DEFAULT_CONFIG, f, allow_unicode=True, default_flow_style=False)
    return CONFIG_FILE


def _deep_merge(base: dict, override: dict):
    """Recursively merge override into base."""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value


def _expand_env_vars(d: dict):
    """Recursively expand ${VAR} in string values."""
    for key, value in d.items():
        if isinstance(value, str):
            d[key] = _expand_env(value)
        elif isinstance(value, dict):
            _expand_env_vars(value)
