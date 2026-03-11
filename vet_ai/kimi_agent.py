from __future__ import annotations

import json
import os
from typing import Any, cast

from openai import OpenAI

from vet_ai.tools import (
    local_answer,
    tool_get_consultation_history,
    tool_get_pet_profile,
    tool_pet_quick_stats,
)


SYSTEM_PROMPT = (
    "Tu es un assistant veterinaire pour tableau de bord clinique. "
    "Quand la question porte sur un animal, utilise les tools pour recuperer ses donnees "
    "et reponds en francais clair avec: profil, points cliniques importants, historique recent, "
    "et recommandations de suivi non diagnostiques."
)


TOOL_SPECS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_pet_profile",
            "description": "Recupere le profil complet d'un animal par prenom.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Prenom de l'animal"}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_consultation_history",
            "description": "Recupere l'historique des consultations d'un animal.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Prenom de l'animal"}
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "pet_quick_stats",
            "description": "Recupere des statistiques rapides de l'animal.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Prenom de l'animal"}
                },
                "required": ["name"],
            },
        },
    },
]


def _run_tool(name: str, args: dict[str, Any], profiles: list[dict[str, Any]]) -> dict[str, Any]:
    pet_name = args.get("name", "")
    if name == "get_pet_profile":
        return tool_get_pet_profile(pet_name, profiles)
    if name == "get_consultation_history":
        return tool_get_consultation_history(pet_name, profiles)
    if name == "pet_quick_stats":
        return tool_pet_quick_stats(pet_name, profiles)
    return {"error": f"Tool inconnue: {name}"}


def _is_local_only() -> bool:
    return os.getenv("USE_LOCAL_ONLY", "false").lower() == "true"


def ask_kimi(messages: list[dict[str, Any]], profiles: list[dict[str, Any]]) -> str:
    api_key = os.getenv("KIMI_API_KEY", "")
    base_url = os.getenv("KIMI_BASE_URL", "https://api.moonshot.ai/v1")
    model = os.getenv("KIMI_MODEL", "kimi-k2-0905-preview")

    if _is_local_only() or not api_key:
        last_user_msg = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
        previous_pet_name: str | None = None

        # Track the latest animal mentioned previously to support pronouns and follow-up queries.
        for msg in messages[:-1]:
            if msg.get("role") != "user":
                continue
            _, previous_pet_name = local_answer(str(msg.get("content", "")), profiles, previous_pet_name)

        answer, _ = local_answer(str(last_user_msg), profiles, previous_pet_name)
        return answer

    client = OpenAI(api_key=api_key, base_url=base_url)

    convo: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}] + messages

    # Tool-calling loop: the model can request local data functions, then we return results.
    for _ in range(3):
        response = client.chat.completions.create(
            model=model,
            messages=cast(Any, convo),
            tools=cast(Any, TOOL_SPECS),
            tool_choice="auto",
            temperature=0.2,
        )

        msg = response.choices[0].message

        if not msg.tool_calls:
            return msg.content or "Aucune reponse generee."

        convo.append(
            {
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
            }
        )

        for tool_call in msg.tool_calls:
            if getattr(tool_call, "type", None) != "function":
                continue

            fn = getattr(tool_call, "function", None)
            if fn is None:
                continue

            fn_name = fn.name
            fn_args = json.loads(fn.arguments or "{}")
            result = _run_tool(fn_name, fn_args, profiles)

            convo.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": fn_name,
                    "content": json.dumps(result, ensure_ascii=True),
                }
            )

    return "Je n'ai pas pu finaliser l'analyse apres plusieurs tours d'outils."
