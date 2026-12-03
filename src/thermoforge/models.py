"""Typed process-stream definitions and input validation."""

from dataclasses import dataclass
from enum import Enum
import math


class StreamKind(str, Enum):
    """Thermal direction of a process stream."""

    HOT = "hot"
    COLD = "cold"


@dataclass(frozen=True, slots=True)
class ProcessStream:
    """A process stream with constant heat-capacity flow rate.

    Temperatures are in degrees Celsius and heat capacity flow is in kW/K.
    """

    name: str
    kind: StreamKind
    supply_c: float
    target_c: float
    cp_kw_per_k: float

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Stream name must be a non-empty string.")
        if not isinstance(self.kind, StreamKind):
            try:
                object.__setattr__(self, "kind", StreamKind(self.kind))
            except (TypeError, ValueError) as error:
                raise ValueError("Stream kind must be 'hot' or 'cold'.") from error
        values = (self.supply_c, self.target_c, self.cp_kw_per_k)
        if any(not isinstance(value, (int, float)) or not math.isfinite(value) for value in values):
            raise ValueError("Stream temperatures and heat-capacity flow must be finite numbers.")
        if not -273.15 <= self.supply_c <= 2000 or not -273.15 <= self.target_c <= 2000:
            raise ValueError("Stream temperatures must be between absolute zero and 2000 °C.")
        if self.cp_kw_per_k <= 0:
            raise ValueError("Heat-capacity flow rate must be greater than zero.")
        if self.kind is StreamKind.HOT and self.supply_c <= self.target_c:
            raise ValueError(f"Hot stream '{self.name}' must cool from supply to target.")
        if self.kind is StreamKind.COLD and self.supply_c >= self.target_c:
            raise ValueError(f"Cold stream '{self.name}' must heat from supply to target.")

    @property
    def heat_duty_kw(self) -> float:
        """Sensible heat load in kW."""
        return self.cp_kw_per_k * abs(self.target_c - self.supply_c)

    def shifted_temperatures(self, dt_min_c: float) -> tuple[float, float]:
        """Return supply and target temperatures shifted for pinch analysis."""
        shift = dt_min_c / 2
        if self.kind is StreamKind.HOT:
            return self.supply_c - shift, self.target_c - shift
        return self.supply_c + shift, self.target_c + shift
