"""The vocabulary of each recipe. Every merchant word is fictional.

Within one profile no word appears twice, none holds a digit or a comma, and none is one of the
ambiguous words. The labels of a profile are the labels of its preset, in the same order.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

__all__ = ["DEFAULT_PROFILE", "PROFILES", "Profile"]


@dataclass(frozen=True, slots=True)
class Profile:
    label_field: str
    vocabulary: Mapping[str, tuple[str, ...]]  # label to the merchant words that mean it
    ambiguous_words: tuple[str, ...] = ("payment", "transfer", "misc")
    provenance: Literal["synthetic"] = "synthetic"

    @property
    def labels(self) -> tuple[str, ...]:
        return tuple(self.vocabulary)


def _profile(label_field: str, vocabulary: dict[str, tuple[str, ...]]) -> Profile:
    return Profile(label_field=label_field, vocabulary=MappingProxyType(vocabulary))


DEFAULT_PROFILE = _profile(
    "category",
    {
        "meals": ("brambleby", "noodlery", "crumbhaus", "saucepot", "tiffinly", "plumfork"),
        "office_supplies": ("papyra", "staplemint", "inkwellow", "clipstead", "tonerly", "foldery"),
        "software": ("codelume", "bytefern", "stackwren", "appquill", "cloudmoss", "devlantern"),
        "travel": ("jetlark", "railwisp", "cabnimbus", "innhaven", "farepine", "tripsorrel"),
        "utilities": ("voltmere", "aquavale", "gasfinch", "fibrenook", "gridhollow", "wattbrook"),
        "rent": ("leasemont", "tenantry", "brickarbor", "lofthollis", "keystead", "rentwillow"),
        "payroll": ("wagewell", "payrowan", "stipendia", "salarix", "crewledger", "paystubly"),
        "bank_fees": ("vaultrow", "feecrest", "cointoll", "ledgerlevy", "overdraftia", "wiremint"),
    },
)

# Example data, not tax advice: which code applies depends on the law that applies to the user.
_SALES_TAX = _profile(
    "tax_code",
    {
        "standard_rate": ("gadgetory", "toolbarn", "printique", "furnishly", "consultix", "signly"),
        "reduced_rate": ("warmhearth", "kilnfuel", "heatwell", "insulite", "solarpatch", "lagwool"),
        "zero_rate": ("breadbarrow", "bookburrow", "greengrove", "millstalk", "pagewren", "cropry"),
        "exempt": ("assurelane", "policyfen", "clinicora", "tuitionly", "lessonloft", "medivale"),
        "out_of_scope": ("dividendry", "wageflow", "levyhall", "penaltia", "donatory", "drawden"),
    },
)

_PURPOSE = _profile(
    "purpose",
    {
        "business": (
            "deskforge",
            "invoicely",
            "boardloom",
            "supplyhive",
            "pitchwell",
            "freightora",
        ),
        "personal": ("gymnook", "toyburrow", "spapetal", "streamora", "petpantry", "holidaze"),
    },
)

# Example data, not accounting advice: it ignores amount thresholds, which a real policy often has.
_TREATMENT = _profile(
    "treatment",
    {
        "capitalise": ("machinora", "lathewright", "serverhold", "vanforge", "fitoutly", "liftora"),
        "expense": ("repairwick", "cleanora", "tonerdrop", "subscribly", "snackbarrow", "postwisp"),
    },
)

# By preset id.
PROFILES: Mapping[str, Profile] = MappingProxyType(
    {
        "transaction-categorisation": DEFAULT_PROFILE,
        "sales-tax-code": _SALES_TAX,
        "business-or-personal": _PURPOSE,
        "capitalise-or-expense": _TREATMENT,
    }
)
