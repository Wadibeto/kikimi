from __future__ import annotations

import re
from typing import Any

from vet_ai.data_store import find_pet_by_name


def tool_get_pet_profile(name: str, profiles: list[dict[str, Any]]) -> dict[str, Any]:
    pet = find_pet_by_name(name, profiles)
    if not pet:
        return {"error": f"Aucun profil trouve pour '{name}'."}

    return {
        "pet_id": pet["pet_id"],
        "name": pet["name"],
        "species": pet["species"],
        "sex": pet["sex"],
        "age_years": pet["age_years"],
        "weight_kg": pet["weight_kg"],
        "owner": pet["owner"],
        "allergies": pet["allergies"],
        "conditions": pet["conditions"],
        "vaccines": pet["vaccines"],
        "last_visit": pet["last_visit"],
    }


def tool_get_consultation_history(name: str, profiles: list[dict[str, Any]]) -> dict[str, Any]:
    pet = find_pet_by_name(name, profiles)
    if not pet:
        return {"error": f"Aucun historique trouve pour '{name}'."}

    consults = pet.get("consultations", [])
    return {
        "name": pet["name"],
        "consultation_count": len(consults),
        "consultations": consults,
    }


def tool_pet_quick_stats(name: str, profiles: list[dict[str, Any]]) -> dict[str, Any]:
    pet = find_pet_by_name(name, profiles)
    if not pet:
        return {"error": f"Aucune statistique disponible pour '{name}'."}

    consults = pet.get("consultations", [])
    last_reason = consults[-1]["reason"] if consults else "Aucune consultation"

    return {
        "name": pet["name"],
        "age_years": pet["age_years"],
        "weight_kg": pet["weight_kg"],
        "consultation_count": len(consults),
        "latest_consultation_reason": last_reason,
    }


def _is_greeting(text: str) -> bool:
    tokens = ["bonjour", "salut", "hello", "bonsoir", "coucou"]
    return any(token in text for token in tokens)


def _extract_age(text: str) -> int | None:
    match = re.search(r"(\d{1,2})\s*ans", text)
    if not match:
        return None
    return int(match.group(1))


def _normalize_text(text: str) -> str:
    return text.lower().strip()


def _is_pathology_question(text: str) -> bool:
    triggers = [
        "explique",
        "explication",
        "c'est quoi",
        "pathologie",
        "maladie",
        "en quoi consiste",
    ]
    return any(trigger in text for trigger in triggers)


def _extract_pathology_from_text(text: str, profiles: list[dict[str, Any]]) -> str | None:
    known_conditions = {
        str(condition)
        for profile in profiles
        for condition in profile.get("conditions", [])
        if str(condition).strip() and str(condition).lower() != "aucune"
    }
    normalized = _normalize_text(text)
    for condition in known_conditions:
        if condition.lower() in normalized:
            return condition
    return None


def _pathology_knowledge(pathology: str) -> str:
    p = pathology.lower()
    if "insuffisance renale" in p or "irc" in p:
        return (
            "L'insuffisance renale chronique correspond a une baisse progressive de la fonction renale. "
            "La prise en charge vise surtout a ralentir l'evolution: alimentation adaptee, hydration, "
            "suivi sanguin/urinaire regulier et surveillance clinique (appetit, poids, energie)."
        )
    if "dermatite atopique" in p:
        return (
            "La dermatite atopique est une inflammation cutanee chronique souvent liee a des allergies "
            "environnementales. Le suivi repose sur le controle du prurit, la gestion des poussées, "
            "les soins de peau et la reduction des facteurs declenchants."
        )
    if "arthrose" in p:
        return (
            "L'arthrose est une degeneration articulaire chronique provoquant douleur et raideur. "
            "On agit via gestion du poids, activite adaptee, anti-douleurs si necessaire, "
            "et parfois physiotherapie."
        )
    if "otite" in p:
        return (
            "Les otites recidivantes sont souvent entretenues par une cause sous-jacente (allergie, anatomie, humidite). "
            "Le traitement combine nettoyage, traitement local et prevention pour eviter les rechutes."
        )
    if "malocclusion" in p:
        return (
            "La malocclusion dentaire correspond a une usure dentaire anormale, frequente chez les lagomorphes. "
            "Le suivi comprend controles dentaires reguliers et alimentation riche en fibres pour limiter les recidives."
        )
    if "picage" in p:
        return (
            "Le picage comportemental est multifactoriel (stress, environnement, ennui, parfois cause medicale). "
            "Le suivi associe enrichissement du milieu, routines stables et reevaluations comportementales."
        )

    return (
        f"La pathologie '{pathology}' necessite un suivi clinique adapte a l'animal et a son contexte. "
        "Si tu veux, je peux te faire un plan de surveillance pratique a partir de son dossier."
    )


def _build_smart_summary(profile: dict[str, Any], history: dict[str, Any]) -> str:
    consultations = history.get("consultations", [])
    last = consultations[-1] if consultations else None

    lines = [
        f"Voici un resume clinique de **{profile['name']}**.",
        "",
        "**Identite**",
        f"- Espece: {profile['species']}",
        f"- Sexe: {profile['sex']}",
        f"- Age: {profile['age_years']} ans",
        f"- Poids: {profile['weight_kg']} kg",
        f"- Proprietaire: {profile['owner']}",
        "",
        "**Contexte medical**",
        f"- Pathologies connues: {', '.join(profile['conditions'])}",
        f"- Allergies: {', '.join(profile['allergies'])}",
        f"- Derniere visite: {profile['last_visit']}",
        f"- Nombre total de consultations: {history['consultation_count']}",
    ]

    if last:
        lines.extend(
            [
                "",
                "**Consultation la plus recente**",
                f"- Date: {last.get('date', 'N/A')}",
                f"- Motif: {last.get('reason', 'N/A')}",
                f"- Constat: {last.get('findings', 'N/A')}",
                f"- Prise en charge: {last.get('treatment', 'N/A')}",
            ]
        )

    lines.extend(
        [
            "",
            "Si tu veux, je peux aussi te faire un resume chronologique complet des anciennes consultations.",
        ]
    )
    return "\n".join(lines)


def _candidate_score(profile: dict[str, Any], text: str, previous_pet_name: str | None) -> int:
    score = 0
    species = str(profile.get("species", "")).lower()
    sex = str(profile.get("sex", "")).lower()

    if profile["name"].lower() in text:
        score += 20

    age = _extract_age(text)
    if age is not None and int(profile.get("age_years", -1)) == age:
        score += 8

    if "chat" in text and species == "chat":
        score += 6
    if "chien" in text and species == "chien":
        score += 6

    if "male" in text and "male" in sex:
        score += 3
    if "femelle" in text and "femelle" in sex:
        score += 3

    for cond in profile.get("conditions", []):
        cond_text = str(cond).lower()
        if cond_text and cond_text in text:
            score += 5

    for allergy in profile.get("allergies", []):
        allergy_text = str(allergy).lower()
        if allergy_text and allergy_text != "aucune" and allergy_text in text:
            score += 5

    owner = str(profile.get("owner", "")).lower()
    if owner and owner in text:
        score += 7

    if previous_pet_name and profile["name"].lower() == previous_pet_name.lower():
        if any(
            token in text
            for token in [
                "lui",
                "elle",
                "le meme",
                "celui",
                "celle",
                "cet animal",
                "animal concerne",
                "ce profil",
                "sa pathologie",
                "son profil",
                "ce chat",
                "ce chien",
                "ce lapin",
                "ce perroquet",
            ]
        ):
            score += 6

        # Favor the previous pet for under-specified follow-up questions.
        if _is_pathology_question(text) or "resume" in text or "profil" in text:
            score += 4

    return score


def _infer_pet_from_query(
    user_text: str,
    profiles: list[dict[str, Any]],
    previous_pet_name: str | None,
) -> tuple[dict[str, Any] | None, bool]:
    text = user_text.lower()
    scored = [(p, _candidate_score(p, text, previous_pet_name)) for p in profiles]
    scored.sort(key=lambda item: item[1], reverse=True)

    top_pet, top_score = scored[0]
    if top_score <= 0:
        return None, False

    # Ambiguous when two pets have almost equal confidence and no explicit name mention.
    second_score = scored[1][1] if len(scored) > 1 else -1
    explicit_name = top_pet["name"].lower() in text
    ambiguous = not explicit_name and (top_score - second_score) <= 1
    return top_pet, ambiguous


def infer_pet_name_from_query(
    user_text: str,
    profiles: list[dict[str, Any]],
    previous_pet_name: str | None = None,
) -> str | None:
    pet, ambiguous = _infer_pet_from_query(user_text, profiles, previous_pet_name)
    if pet is None or ambiguous:
        return None
    return str(pet["name"])


def local_answer(
    user_text: str,
    profiles: list[dict[str, Any]],
    previous_pet_name: str | None = None,
) -> tuple[str, str | None]:
    text = _normalize_text(user_text)

    if _is_greeting(text):
        return (
            "Bonjour docteur. Je peux identifier un animal par son nom ou ses caracteristiques "
            "(espece, age, sexe, pathologie, derniere visite) et produire un resume intelligent.",
            previous_pet_name,
        )

    inferred_pet, ambiguous = _infer_pet_from_query(user_text, profiles, previous_pet_name)
    extracted_pathology = _extract_pathology_from_text(text, profiles)

    if not inferred_pet and _is_pathology_question(text) and extracted_pathology:
        return (
            f"Voici une explication simple de la pathologie '{extracted_pathology}':\n\n"
            f"{_pathology_knowledge(extracted_pathology)}\n\n"
            "Si tu veux, je peux aussi essayer de retrouver quel animal du dossier est concerne.",
            previous_pet_name,
        )

    if not inferred_pet:
        return (
            "Je n'ai pas assez d'indices pour identifier l'animal. "
            "Tu peux donner un critere comme: 'le chat de 7 ans' ou 'le chien avec dermatite atopique'.",
            previous_pet_name,
        )

    if ambiguous:
        return (
            "J'ai plusieurs profils possibles avec ces indices. "
            "Peux-tu preciser un detail supplementaire (age exact, espece, proprietaire, pathologie) ?",
            previous_pet_name,
        )

    profile = tool_get_pet_profile(inferred_pet["name"], profiles)
    history = tool_get_consultation_history(inferred_pet["name"], profiles)

    if "error" in profile:
        return profile["error"], previous_pet_name

    if _is_pathology_question(text):
        requested_pathology: str | None = extracted_pathology
        if not requested_pathology and profile.get("conditions"):
            requested_pathology = str(profile["conditions"][0])

        if requested_pathology:
            explanation = _pathology_knowledge(requested_pathology)
            return (
                f"Pour {profile['name']}, voici l'explication de la pathologie '{requested_pathology}':\n\n"
                f"{explanation}\n\n"
                "Je peux aussi te proposer les points de surveillance a rappeler au proprietaire.",
                inferred_pet["name"],
            )

    return _build_smart_summary(profile, history), inferred_pet["name"]
