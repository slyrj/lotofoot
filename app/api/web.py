import json, logging
from datetime import date, timedelta
from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.database.models import Match
from app.services.ai_service import predict_match, SEUIL_CONFIANCE, PROVIDERS
from app.services.init_data import sync_matchs

router = APIRouter()
templates = Jinja2Templates(directory="app/web/templates")
logger = logging.getLogger("lotofoot.web")

TODAY = date.today().strftime("%Y-%m-%d")
DAYS = [(date.today() + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(3)]


def _provider(request: Request) -> str:
    return request.cookies.get("ai_provider", "mistral")


def _match_to_dict(m: Match) -> dict:
    return {
        "api_id": m.api_id, "competition": m.competition,
        "equipe_dom": m.equipe_dom, "equipe_dom_logo": m.equipe_dom_logo,
        "equipe_ext": m.equipe_ext, "equipe_ext_logo": m.equipe_ext_logo,
        "date_match": m.date_match, "heure": m.heure, "stade": m.stade,
        "rang_dom": m.rang_dom, "rang_ext": m.rang_ext,
        "points_dom": m.points_dom, "points_ext": m.points_ext,
        "forme_dom": m.forme_dom, "forme_ext": m.forme_ext,
        "buts_marques_dom": m.buts_marques_dom, "buts_encaisses_dom": m.buts_encaisses_dom,
        "buts_marques_ext": m.buts_marques_ext, "buts_encaisses_ext": m.buts_encaisses_ext,
        "cote_1": m.cote_1, "cote_n": m.cote_n, "cote_2": m.cote_2,
        "statut": m.statut,
    }


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, db: Session = Depends(get_db)):
    matchs_par_jour = {}
    for day in DAYS:
        matchs = db.query(Match).filter(Match.date_match == day, Match.statut == "NS").all()
        if matchs:
            matchs_par_jour[day] = matchs

    # Stats globales
    total = db.query(Match).count()
    predictions_ok = db.query(Match).filter(Match.prediction_faite == True).count()
    correctes = db.query(Match).filter(Match.prediction_correcte == True).count()
    taux = round(correctes / predictions_ok * 100) if predictions_ok else 0

    return templates.TemplateResponse(request=request, name="dashboard.html", context={
        "title": "LotoFoot IA",
        "matchs_par_jour": matchs_par_jour,
        "today": TODAY,
        "days": DAYS,
        "total": total,
        "predictions_ok": predictions_ok,
        "taux": taux,
        "provider": _provider(request),
        "providers": PROVIDERS,
        "seuil": SEUIL_CONFIANCE,
    })


@router.get("/match/{match_id}", response_class=HTMLResponse)
async def match_detail(request: Request, match_id: int, db: Session = Depends(get_db)):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match introuvable")

    prediction = None
    if match.prediction_json:
        try:
            prediction = json.loads(match.prediction_json)
        except Exception:
            pass

    return templates.TemplateResponse(request=request, name="match_detail.html", context={
        "title": f"{match.equipe_dom} vs {match.equipe_ext}",
        "match": match,
        "prediction": prediction,
        "provider": _provider(request),
        "seuil": SEUIL_CONFIANCE,
    })


@router.post("/predict/{match_id}")
async def predict(match_id: int, request: Request, db: Session = Depends(get_db)):
    match = db.query(Match).filter(Match.id == match_id).first()
    if not match:
        return JSONResponse({"error": "Match introuvable"}, status_code=404)

    provider = _provider(request)
    result = predict_match(_match_to_dict(match), provider=provider)

    match.prediction_json = json.dumps(result, ensure_ascii=False)
    match.prediction_resultat = result.get("resultat")
    match.prediction_confiance = result.get("confiance")
    match.prediction_score = result.get("score_predit")
    match.prediction_faite = True
    db.commit()
    return JSONResponse(result)


@router.get("/top-pronostics", response_class=HTMLResponse)
async def top_pronostics(request: Request, db: Session = Depends(get_db)):
    """Matchs où l'IA est la plus confiante."""
    matchs = db.query(Match).filter(
        Match.prediction_faite == True,
        Match.prediction_confiance >= SEUIL_CONFIANCE,
        Match.statut == "NS"
    ).order_by(Match.prediction_confiance.desc()).all()

    top = []
    for m in matchs:
        pred = None
        if m.prediction_json:
            try: pred = json.loads(m.prediction_json)
            except: pass
        top.append({"match": m, "prediction": pred})

    return templates.TemplateResponse(request=request, name="top_pronostics.html", context={
        "title": "Top Pronostics",
        "top": top,
        "seuil": SEUIL_CONFIANCE,
        "provider": _provider(request),
    })


@router.post("/set-provider")
async def set_provider(request: Request):
    body = await request.json()
    provider = body.get("provider", "mistral").lower()
    if provider not in PROVIDERS:
        return JSONResponse({"error": "provider invalide"}, status_code=400)
    response = JSONResponse({"status": "ok", "provider": provider})
    response.set_cookie("ai_provider", provider, max_age=60*60*24*30)
    return response


@router.post("/sync")
async def sync(db: Session = Depends(get_db)):
    try:
        n = sync_matchs(db)
        return JSONResponse({"status": "ok", "message": f"{n} matchs synchronisés"})
    except Exception as e:
        return JSONResponse({"status": "error", "message": str(e)}, status_code=500)


@router.get("/test")
async def test():
    return {"status": "ok", "date": TODAY}
