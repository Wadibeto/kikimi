# Vet Dashboard IA avec Kimi (Streamlit)

Prototype d'application web pour un veterinaire:
- Dashboard des profils animaliers
- Historique de consultations
- Chatbot IA qui peut demander des tools internes pour resumer un profil

## 1) Prerequis

- Python 3.10+
- Cle API Kimi (Moonshot) pour le mode cloud

## 2) Installation

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 3) Configuration Kimi

Copier `.env.example` vers `.env` puis renseigner la cle:

```env
KIMI_API_KEY=...
KIMI_BASE_URL=https://api.moonshot.ai/v1
KIMI_MODEL=kimi-k2-0905-preview
USE_LOCAL_ONLY=false
```

Notes:
- Si `KIMI_API_KEY` est vide ou `USE_LOCAL_ONLY=true`, l'appli bascule en mode local sans API externe.
- Le mode local est utile pour prototyper hors-ligne.

## 4) Lancer l'application

```bash
streamlit run app.py
```

Puis ouvrir l'URL affichee (souvent `http://localhost:8501`).

## 5) Comment fonctionne l'IA

Le module `vet_ai/kimi_agent.py`:
- Envoie les messages du chat a Kimi (API compatible OpenAI)
- Declare 3 tools internes:
  - `get_pet_profile`
  - `get_consultation_history`
  - `pet_quick_stats`
- Si Kimi choisit un tool, l'appli execute le tool localement sur les donnees JSON
- Le resultat est renvoye au modele pour produire une reponse finale structuree

C'est une architecture RAG/tools simple: le modele raisonne, et les donnees sensibles restent cote serveur.

## 6) Optimisations conseillees

- Remplacer le JSON par une base SQL (PostgreSQL) des que le volume augmente
- Ajouter une couche d'authentification (veterinaire, assistant, admin)
- Journaliser les prompts/reponses pour audit medical
- Ajouter cache Streamlit (`st.cache_data`) pour les lectures lourdes
- Limiter le nombre de tours tools pour maitriser les couts API
- Mettre en place des tests de non-regression sur des cas cliniques typiques

## 7) Kimi en local pour un futur site internet?

- Kimi est generalement consomme via API cloud (latence + cout + governance a cadrer)
- Pour du 100% local, il faut un autre LLM open-weight execute on-prem (vLLM/Ollama par exemple)
- Strategie hybride recommandee:
  - Local pour extraction/synthese non sensible
  - Cloud Kimi pour raisonnements complexes
  - Chiffrement + anonymisation des donnees avant envoi

## 8) Structure

- `app.py`: UI Streamlit
- `data/animal_profiles.json`: donnees de demo
- `vet_ai/data_store.py`: acces et stats donnees
- `vet_ai/tools.py`: tools analytiques locales
- `vet_ai/kimi_agent.py`: orchestration Kimi + tool-calling
