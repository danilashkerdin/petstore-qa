"""Typed runtime settings for the test framework.

Every value can be overridden with environment variables prefixed with ``PETSTORE_``:
``PETSTORE_BASE_URL``, ``PETSTORE_TIMEOUT``, ``PETSTORE_RUN_SEED``.
"""

from __future__ import annotations

import secrets
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

# The service under test is bound to this exact image. Every report and every defect
# card refers to it — changing the digest means a new quality judgement.
IMAGE_DIGEST = "sha256:7013040e865d642be5ddafd113116710acdb16addb0c4c59d29f0a6d68d2aa93"
IMAGE = f"swaggerapi/petstore3@{IMAGE_DIGEST}"
GITHUB_REPO = "danilashkerdin/petstore-qa"


class Settings(BaseSettings):
    """Framework settings resolved once per process."""

    model_config = SettingsConfigDict(env_prefix="PETSTORE_", extra="ignore", frozen=True)

    base_url: str = "http://localhost:8080"
    api_prefix: str = "/api/v3"
    timeout: float = 15.0
    #: Pin the run seed to reproduce a specific set of IDs (``PETSTORE_RUN_SEED``).
    run_seed: int | None = None
    github_repo: str = GITHUB_REPO

    @property
    def api_url(self) -> str:
        """Base URL of the API itself (``base_url`` + ``api_prefix``)."""
        return self.base_url.rstrip("/") + self.api_prefix

    @property
    def github_url(self) -> str:
        """HTTPS URL of the repository that hosts tests and defect cards."""
        return f"https://github.com/{self.github_repo}"


@lru_cache(maxsize=1)
def settings() -> Settings:
    """Process-wide settings (cached: env is read once per run)."""
    return Settings()


@lru_cache(maxsize=1)
def run_seed() -> int:
    """Seed of this run: ``PETSTORE_RUN_SEED`` or a random 8-digit value drawn once per process."""
    pinned = settings().run_seed
    if pinned is not None:
        return pinned
    return secrets.randbelow(90_000_000) + 10_000_000
