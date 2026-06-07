"""
Service IA multi-provider : Mistral / Claude / OpenAI
Reçoit les stats brutes d'un match et prédit 1 / N / 2 + score
"""
import json, logging, httpx
from config.settings import settings

logger = logging.getLogger("lotofoot.ai")
SEUIL_CONFIANCE = 55
PROVIDERS = ["mistral", "claude", "openai"]


def _build_prompt(match: dict) -> str:
    return f"""Tu es un expert en analyse football. Analyse ce match et réponds UNIQUEMENT en JSON valide.

MATCH : {match['equipe_dom']} vs {match['equipe_ext']}
Compétition : {match['competition']} | Date : {match['date_match']} {match['heure']}
Stade : {match.get('stade', '?')}

DONNÉES DOMICILE ({match['equipe_dom']}) :
- Classement : {match.get('rang_dom', '?')}e | Points : {match.get('points_dom', '?')}
- Forme (5 derniers) : {match.get('forme_dom', '?')} (W=victoire, D=nul, L=défaite)
- Buts marqués/match : {match.get('buts_marques_dom', '?')}
- Buts encaissés/match : {match.get('buts_encaisses_dom', '?')}

DONNÉES EXTÉRIEUR ({match['equipe_ext']}) :
- Classement : {match.get('rang_ext', '?')}e | Points : {match.get('points_ext', '?')}
- Forme (5 derniers) : {match.get('forme_ext', '?')}
- Buts marqués/match : {match.get('buts_marques_ext', '?')}
- Buts encaissés/match : {match.get('buts_encaisses_ext', '?')}

COTES BOOKMAKER : 1={match.get('cote_1','?')} N={match.get('cote_n','?')} 2={match.get('cote_2','?')}

Réponds UNIQUEMENT avec ce JSON (rien d'autre) :
{{
  "resultat": "1" ou "N" ou "2",
  "score_predit": "X-Y",
  "confiance": <entier 0-100>,
  "analyse_dom": "<force/faiblesse domicile en 1 phrase>",
  "analyse_ext": "<force/faiblesse extérieur en 1 phrase>",
  "facteur_cle": "<l'élément décisif de ce match en 1 phrase>",
  "conseil": "<conseil concret parieur 1 phrase>"
}}

Règles confiance : >75 si un favori clair, 50-75 si légère tendance, <50 si match très ouvert."""


def _parse(content: str) -> dict:
    c = content.strip()
    if "```" in c:
        c = c.split("```")[1]
        if c.startswith("json"): c = c[4:]
    return json.loads(c.strip())


def _mistral(prompt):
    if not settings.MISTRAL_API_KEY:
        return {"confiance": 0, "erreur": "Clé Mistral manquante (MISTRAL_API_KEY dans .env)"}
    r = httpx.post("https://api.mistral.ai/v1/chat/completions",
        headers={"Authorization": f"Bearer {settings.MISTRAL_API_KEY}", "Content-Type": "application/json"},
        json={"model": "mistral-small-latest", "messages": [{"role": "user", "content": prompt}],
              "max_tokens": 500, "temperature": 0.2}, timeout=30)
    r.raise_for_status()
    return _parse(r.json()["choices"][0]["message"]["content"])


def _claude(prompt):
    if not settings.CLAUDE_API_KEY:
        return {"confiance": 0, "erreur": "Clé Claude manquante (CLAUDE_API_KEY dans .env)"}
    r = httpx.post("https://api.anthropic.com/v1/messages",
        headers={"x-api-key": settings.CLAUDE_API_KEY, "anthropic-version": "2023-06-01",
                 "Content-Type": "application/json"},
        json={"model": "claude-haiku-4-5-20251001", "max_tokens": 500,
              "messages": [{"role": "user", "content": prompt}]}, timeout=30)
    r.raise_for_status()
    return _parse(r.json()["content"][0]["text"])


def _openai(prompt):
    if not settings.OPENAI_API_KEY:
        return {"confiance": 0, "erreur": "Clé OpenAI manquante (OPENAI_API_KEY dans .env)"}
    r = httpx.post("https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}", "Content-Type": "application/json"},
        json={"model": "gpt-4o-mini", "messages": [{"role": "user", "content": prompt}],
              "max_tokens": 500, "temperature": 0.2}, timeout=30)
    r.raise_for_status()
    return _parse(r.json()["choices"][0]["message"]["content"])


def predict_match(match: dict, provider: str = None) -> dict:
    active = (provider or settings.AI_PROVIDER or "mistral").lower()
    try:
        prompt = _build_prompt(match)
        if active == "claude":   result = _claude(prompt)
        elif active == "openai": result = _openai(prompt)
        else:                    result = _mistral(prompt)
        result["provider"] = active
        logger.info(f"{match['equipe_dom']} vs {match['equipe_ext']} | {active} | {result.get('resultat','?')} conf={result.get('confiance','?')}%")
        return result
    except json.JSONDecodeError:
        return {"confiance": 0, "erreur": "Réponse IA invalide (JSON malformé)"}
    except Exception as e:
        logger.error(f"Erreur IA ({active}) : {e}")
        return {"confiance": 0, "erreur": f"Erreur {active} : {str(e)}"}
