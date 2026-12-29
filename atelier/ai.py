"""Contratos para integrações futuras. Nenhum provedor habilitado."""

from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class Recommendation:
    specialty: str
    prompt_version: str
    model: str
    item_ids: tuple[int, ...]
    rationale: str
    confidence: float

    def validate(self, available: set[int]) -> None:
        if not all(
            isinstance(s, str) and s.strip()
            for s in (self.specialty, self.prompt_version, self.model, self.rationale)
        ):
            raise ValueError("Origem ou justificativa ausente")
        if not 0 <= self.confidence <= 1 or not set(self.item_ids) <= available:
            raise ValueError("Confiança ou peças inválidas")


class Provider(Protocol):
    def analyze(self, image: bytes) -> str: ...
    def classify(self, description: str) -> dict[str, str]: ...
    def recommend(self, brief: str, inventory: dict[int, str]) -> Recommendation: ...
    def call_tool(
        self, name: Literal["list_items", "list_looks"], query: str
    ) -> list[int]: ...
    def generate(self, brief: str) -> bytes: ...
    def try_on(self, portrait: bytes, garments: list[bytes]) -> bytes: ...
