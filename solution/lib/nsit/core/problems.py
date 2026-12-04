"""A problem found in stored data: returned as a value, never raised."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Severity(str, Enum):
    ERROR = "error"  # the entry (or setting) is not used
    WARNING = "warning"  # it is used, but someone should look


@dataclass(frozen=True)
class Problem:
    where: str  # an entry id, or a file name
    field: str  # the field or setting, "" for the whole thing
    message: str
    severity: Severity = Severity.ERROR

    def __str__(self) -> str:
        location = f"{self.where}.{self.field}" if self.field else self.where
        return f"{self.severity.value}: {location}: {self.message}"
