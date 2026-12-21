from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Livestock:
    source: Path
    name: str
    price: Any = None
    lifespan: Any = None
    cub_stage: Any = None
    male: str = ""
    female: str = ""
    cub: str = ""
    manure_amount: Any = None
    manure_interval: Any = None
    wandering_distance: Any = None
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class HorseBreed:
    source: Path
    name: str
    price: Any = None
    stats: dict[str, Any] = field(default_factory=dict)
    default_traits: tuple[str, ...] = ()


@dataclass(frozen=True)
class HorseTier:
    source: Path
    breed: str
    tier: str
    skills: str = ""
    equipment: str = ""
    appearance_variants: tuple[str, ...] = ()


@dataclass(frozen=True)
class HorseTrait:
    source: Path
    name: str
    description: str = ""
    effects: tuple[str, ...] = ()
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class QuestAnimal:
    source: Path
    name: str
    species: str = ""
    breed: str = ""
    life_stage: str = ""
    gender: str = ""
    skills: str = ""
    equipment: str = ""
    special: tuple[str, ...] = ()
