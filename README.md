# ⚽ LotoFoot IA

Prédictions 1/N/2 pour les prochains matchs de foot européen,  
générées par IA (Mistral / Claude / GPT-4) à partir des stats réelles.

---

## 🚀 Démarrage local (Windows VSCode)

```bat
git clone https://github.com/TON_USER/lotofoot-ia.git
cd lotofoot-ia
start.bat
```

Puis ouvre http://127.0.0.1:8000

---

## 🔑 Configuration (.env)

Copie `.env` et remplis :

```
# API Foot gratuite — inscription sur https://www.api-football.com/
FOOTBALL_API_KEY=ta_cle_ici

# Au moins une clé IA
MISTRAL_API_KEY=
CLAUDE_API_KEY=
OPENAI_API_KEY=

AI_PROVIDER=mistral
```

**Sans FOOTBALL_API_KEY** : des données de démo sont chargées automatiquement.

---

## 📡 Ligues couvertes (plan gratuit API-Football)

- 🇫🇷 Ligue 1
- 🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League
- 🇪🇸 La Liga
- 🇩🇪 Bundesliga
- 🇮🇹 Serie A
- 🏆 Champions League
- 🏆 Europa League

---

## 🌐 Déploiement sur Render.com

### Étape 1 — GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/TON_USER/lotofoot-ia.git
git push -u origin main
```

### Étape 2 — Render

1. Va sur https://render.com → **New → Web Service**
2. Connecte ton repo GitHub
3. Render détecte le `render.yaml` automatiquement
4. Dans **Environment**, ajoute :
   - `FOOTBALL_API_KEY` → ta clé API-Football
   - `MISTRAL_API_KEY` (ou Claude/OpenAI) → ta clé IA
5. Clique **Deploy**

La base PostgreSQL `lotofoot-db` est créée automatiquement par le `render.yaml`.

---

## 🤖 Comment ça marche

```
API-Football → matchs des 3 prochains jours
     ↓ stats : classement, forme, buts/match, cotes
    IA (Mistral/Claude/GPT) → analyse et prédit 1/N/2
     ↓
Interface web → résultat + score prédit + % confiance
```

---

## ⚠️ Disclaimer

Pronostics à titre informatif uniquement. Jouez responsable.
