from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from vet_ai.data_store import global_stats, load_profiles
from vet_ai.kimi_agent import ask_kimi
from vet_ai.tools import infer_pet_name_from_query


load_dotenv()

st.set_page_config(page_title="Vet Dashboard + Kimi", page_icon="🐾", layout="wide")
st.title("Dashboard Veterinaire IA")
st.caption("Profils animaliers, historique clinique et assistant conversationnel base sur Kimi.")

profiles = load_profiles()
stats = global_stats(profiles)

if "focus_pet_name" not in st.session_state:
    st.session_state.focus_pet_name = None

k1, k2, k3, k4 = st.columns(4)
k1.metric("Animaux suivis", stats["total_pets"])
k2.metric("Consultations", stats["total_consultations"])
k3.metric("Age moyen", f"{stats['average_age']} ans")
k4.metric("Poids moyen", f"{stats['average_weight']} kg")

if st.session_state.focus_pet_name:
    focus_pet = next((p for p in profiles if p["name"] == st.session_state.focus_pet_name), None)
    if focus_pet:
        st.markdown("### Profil detecte")
        f1, f2, f3, f4, f5 = st.columns(5)
        f1.metric("Animal", focus_pet["name"])
        f2.metric("Age", f"{focus_pet['age_years']} ans")
        f3.metric("Poids", f"{focus_pet['weight_kg']} kg")
        f4.metric("Consultations", len(focus_pet.get("consultations", [])))
        f5.metric("Derniere visite", focus_pet.get("last_visit", "N/A"))

        st.caption(
            f"Espece: {focus_pet['species']} | Sexe: {focus_pet['sex']} | "
            f"Pathologies: {', '.join(focus_pet.get('conditions', ['N/A']))}"
        )

        with st.expander("Voir les consultations recentes", expanded=False):
            recent_consults = pd.DataFrame(focus_pet.get("consultations", [])).tail(3)
            st.dataframe(recent_consults, use_container_width=True, hide_index=True)

left, right = st.columns([1.2, 1])

with left:
    st.subheader("Base animaux")
    df = pd.DataFrame(
        [
            {
                "ID": p["pet_id"],
                "Prenom": p["name"],
                "Espece": p["species"],
                "Sexe": p["sex"],
                "Age": p["age_years"],
                "Poids (kg)": p["weight_kg"],
                "Proprietaire": p["owner"],
                "Derniere visite": p["last_visit"],
            }
            for p in profiles
        ]
    )
    st.dataframe(df, use_container_width=True, hide_index=True)

    pet_names = [p["name"] for p in profiles]
    selected_name = st.selectbox("Voir un profil", pet_names)
    selected_pet = next(p for p in profiles if p["name"] == selected_name)
    st.session_state.focus_pet_name = selected_name

    st.markdown("### Fiche animal")
    st.write(
        f"**{selected_pet['name']}** - {selected_pet['species']} {selected_pet['sex'].lower()} de "
        f"{selected_pet['age_years']} ans, {selected_pet['weight_kg']} kg"
    )
    st.write(f"Proprietaire: {selected_pet['owner']}")
    st.write(f"Pathologies: {', '.join(selected_pet['conditions'])}")
    st.write(f"Allergies: {', '.join(selected_pet['allergies'])}")

    st.markdown("### Historique des consultations")
    hist_df = pd.DataFrame(selected_pet.get("consultations", []))
    st.dataframe(hist_df, use_container_width=True, hide_index=True)

with right:
    st.subheader("Chatbot IA (Kimi)")
    st.caption("Exemple: 'Fais-moi un resume du profil animal de Minou avec ses anciennes consultations'.")

    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "Bonjour docteur, je peux resumer un profil animal et son historique clinique.",
            }
        ]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input("Pose ta question clinique...")

    if prompt:
        inferred_name = infer_pet_name_from_query(
            prompt,
            profiles,
            st.session_state.focus_pet_name,
        )
        if inferred_name:
            st.session_state.focus_pet_name = inferred_name

        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Analyse en cours..."):
                answer = ask_kimi(st.session_state.messages, profiles)
                st.markdown(answer)

        st.session_state.messages.append({"role": "assistant", "content": answer})

st.divider()
st.caption(f"Derniere mise a jour dashboard: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
