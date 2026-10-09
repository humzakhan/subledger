"""Fictional transaction wording: a built-in pool and an optional accepted artifact.

Wording changes only the description text of fictional rows. Amounts, dates and
signs are decided by code. The optional artifact is an immutable local JSON file
of already-accepted descriptions plus the model/prompt provenance that produced
them; this module never calls a model or opens a network connection. Licence and
release permission of model output are operator-defined and recorded in the
artifact's `permission_note`; they are never assumed.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from pathlib import Path

from pydantic import Field, ValidationError, model_validator

from finlab.contracts import ContractModel
from finlab.errors import FinlabError

WORDING_VERSION = "synth-wording-1"
MAX_ARTIFACT_BYTES = 1_048_576
MAX_DESCRIPTION_CHARS = 96
MAX_ENTRIES_PER_POOL = 2_000
_KINDS = ("debit", "credit", "fee")
# Rejects long digit runs (look like account/card numbers), URLs, e-mail and control text.
_FORBIDDEN = re.compile(r"\d{6,}|https?:|www\.|@|[\x00-\x1f\x7f<>&{}\\]", re.IGNORECASE)

_BUILTIN: dict[str, dict[str, tuple[str, ...]]] = {
    "en": {
        "debit": (
            "Maple Street Grocer", "Lakeside Cafe", "Northgate Pharmacy", "Transit pass reload",
            "Corner Hardware", "Pine Valley Fuel", "Streaming service monthly", "Harbour Books",
            "Riverbend Bakery", "Eastfield Garden Supply", "Summit Fitness monthly",
            "Online purchase - Lakeside Outfitters seasonal clearance order reference 55812",
            "Interac e-Transfer sent to fictional contact",
        ),
        "credit": (
            "Payroll deposit - Example Employer", "Transfer received", "Refund - Corner Hardware",
            "Government benefit sample payment", "Refund - Harbour Books", "Deposit - sample cheque",
        ),
        "fee": ("Monthly account fee", "Service charge", "Interest charged on purchases",
                "Paper statement fee", "Overdraft handling fee"),
    },
    "fr": {
        "debit": (
            "Épicerie du Marché", "Café Lumière", "Pharmacie Beauséjour", "Recharge titre de transport",
            "Quincaillerie du Coin", "Station Pin-Vert carburant", "Abonnement vidéo mensuel",
            "Librairie du Port", "Boulangerie Rive-Sud", "Jardinerie Champ-Est",
            "Abonnement conditionnement physique",
            "Achat en ligne - Outilleur du Lac liquidation saisonnière commande référence 55812",
            "Virement Interac envoyé à un contact fictif",
        ),
        "credit": (
            "Dépôt de paie - Employeur Exemple", "Virement reçu", "Remboursement - Quincaillerie du Coin",
            "Paiement d'allocation fictif", "Remboursement - Librairie du Port", "Dépôt - chèque exemple",
        ),
        "fee": ("Frais mensuels du compte", "Frais de service", "Intérêts sur achats",
                "Frais de relevé papier", "Frais de gestion de découvert"),
    },
}


class WordingEntries(ContractModel):
    debit: tuple[str, ...] = Field(default=(), max_length=MAX_ENTRIES_PER_POOL)
    credit: tuple[str, ...] = Field(default=(), max_length=MAX_ENTRIES_PER_POOL)
    fee: tuple[str, ...] = Field(default=(), max_length=MAX_ENTRIES_PER_POOL)


class WordingArtifact(ContractModel):
    """Accepted-output file. Review of each description is the operator's act."""
    wording_version: str = Field(default=WORDING_VERSION, pattern=r"^synth-wording-1$")
    model: str = Field(min_length=1, max_length=120)
    model_version: str = Field(min_length=1, max_length=120)
    prompt_id: str = Field(min_length=1, max_length=120)
    prompt_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    generation_seed: int = Field(ge=0, strict=True)
    permission_note: str = Field(min_length=1, max_length=1000)
    en: WordingEntries = Field(default_factory=WordingEntries)
    fr: WordingEntries = Field(default_factory=WordingEntries)

    @model_validator(mode="after")
    def _entries(self) -> WordingArtifact:
        for language in (self.en, self.fr):
            for kind in _KINDS:
                texts: tuple[str, ...] = getattr(language, kind)
                if len(set(texts)) != len(texts):
                    raise ValueError("duplicate description")
                for text in texts:
                    if (not text.strip() or text != text.strip() or len(text) > MAX_DESCRIPTION_CHARS
                            or _FORBIDDEN.search(text)):
                        raise ValueError("unacceptable description")
        return self


class WordingPool:
    """Immutable lookup. `wording_id` is the artifact's SHA-256 (None = built-in)."""

    def __init__(self, wording_id: str | None,
                 pools: dict[str, dict[str, tuple[str, ...]]]) -> None:
        self.wording_id = wording_id
        self._pools = pools

    def choose(self, language: str, kind: str, rng: random.Random) -> str:
        return rng.choice(self._pools[language][kind])


def builtin_pool() -> WordingPool:
    return WordingPool(None, _BUILTIN)


def load_wording_pool(path: Path) -> WordingPool:
    """Bounded read of an accepted-wording artifact; empty kinds fall back to built-in.

    `wording_id` is the SHA-256 of the file bytes. The scenario generator requires
    it to equal the recipe's `wording_id`, so a swapped artifact cannot go unnoticed.
    """
    try:
        with path.open("rb") as stream:
            payload = stream.read(MAX_ARTIFACT_BYTES + 1)
        if len(payload) > MAX_ARTIFACT_BYTES:
            raise FinlabError("invalid_wording", "Wording artifact exceeds size limit.", exit_code=2)
        artifact = WordingArtifact.model_validate(json.loads(payload.decode("utf-8")))
    except (OSError, UnicodeError, ValueError, ValidationError) as exc:
        raise FinlabError("invalid_wording", "Cannot read a valid wording artifact.",
                          exit_code=2) from exc
    pools: dict[str, dict[str, tuple[str, ...]]] = {}
    for language in ("en", "fr"):
        entries = getattr(artifact, language)
        pools[language] = {kind: getattr(entries, kind) or _BUILTIN[language][kind] for kind in _KINDS}
    return WordingPool(hashlib.sha256(payload).hexdigest(), pools)
