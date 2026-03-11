from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "animal_profiles.json"


def load_profiles() -> list[dict[str, Any]]:
    with DATA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def find_pet_by_name(name: str, profiles: list[dict[str, Any]]) -> dict[str, Any] | None:
    query = name.strip().lower()
    for profile in profiles:
        if profile["name"].lower() == query:
            return profile
    return None


def global_stats(profiles: list[dict[str, Any]]) -> dict[str, Any]:
    total_pets = len(profiles)
    total_consults = sum(len(p.get("consultations", [])) for p in profiles)
    avg_age = round(sum(float(p.get("age_years", 0)) for p in profiles) / max(total_pets, 1), 1)
    avg_weight = round(sum(float(p.get("weight_kg", 0)) for p in profiles) / max(total_pets, 1), 1)

    species_count: dict[str, int] = {}
    for p in profiles:
        species = p.get("species", "Inconnu")
        species_count[species] = species_count.get(species, 0) + 1

    return {
        "total_pets": total_pets,
        "total_consultations": total_consults,
        "average_age": avg_age,
        "average_weight": avg_weight,
        "species_distribution": species_count,
    }
