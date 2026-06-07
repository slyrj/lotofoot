@echo off
echo === LotoFoot IA - Demarrage local ===

if not exist .venv (
    echo Creation de l environnement virtuel...
    python -m venv .venv
)

call .venv\Scripts\activate.bat

echo Installation des dependances...
pip install -r requirements.txt --quiet

echo.
echo Rappel : configurez votre cle FOOTBALL_API_KEY dans le fichier .env
echo Rappel : configurez au moins une cle IA (MISTRAL_API_KEY, CLAUDE_API_KEY ou OPENAI_API_KEY)
echo.

echo Demarrage du serveur sur http://127.0.0.1:8000
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
