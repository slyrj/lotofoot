"""
Synchronisation des matchs depuis API-Football + enrichissement stats
"""
import logging, json
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.database.models import Match
from app.collectors.football_collector import (
    fetch_matchs_prochains, fetch_stats_equipe, fetch_classement, LIGUES
)

logger = logging.getLogger("lotofoot.init")


def sync_matchs(db: Session) -> int:
    matchs_api = fetch_matchs_prochains(jours=3)
    if not matchs_api:
        logger.warning("Aucun match récupéré depuis l'API")
        return 0

    classements = {}
    saison = int(date.today().strftime("%Y")) - (1 if date.today().month < 7 else 0)

    count = 0
    for m in matchs_api:
        existing = db.query(Match).filter(Match.api_id == m["api_id"]).first()
        if existing:
            existing.statut = m["statut"]
            if m["score_dom"] is not None:
                existing.score_dom = m["score_dom"]
                existing.score_ext = m["score_ext"]
            db.commit()
            continue

        lid = m["competition_id"]
        if lid not in classements:
            classements[lid] = fetch_classement(lid, saison)
        cl = classements.get(lid, {})

        rang_dom    = cl.get(m["equipe_dom_id"], {}).get("rang")
        points_dom  = cl.get(m["equipe_dom_id"], {}).get("points")
        rang_ext    = cl.get(m["equipe_ext_id"], {}).get("rang")
        points_ext  = cl.get(m["equipe_ext_id"], {}).get("points")

        stats_dom = fetch_stats_equipe(m["equipe_dom_id"], lid, saison) if m["equipe_dom_id"] else {}
        stats_ext = fetch_stats_equipe(m["equipe_ext_id"], lid, saison) if m["equipe_ext_id"] else {}

        match = Match(
            api_id=m["api_id"],
            competition=m["competition"],
            competition_id=m["competition_id"],
            saison=m["saison"],
            journee=str(m.get("journee", "")),
            equipe_dom=m["equipe_dom"],
            equipe_dom_id=m["equipe_dom_id"],
            equipe_dom_logo=m["equipe_dom_logo"],
            equipe_ext=m["equipe_ext"],
            equipe_ext_id=m["equipe_ext_id"],
            equipe_ext_logo=m["equipe_ext_logo"],
            date_match=m["date_match"],
            heure=m["heure"],
            stade=m.get("stade", ""),
            statut=m["statut"],
            rang_dom=rang_dom, points_dom=points_dom,
            rang_ext=rang_ext, points_ext=points_ext,
            forme_dom=stats_dom.get("forme", ""),
            forme_ext=stats_ext.get("forme", ""),
            buts_marques_dom=stats_dom.get("buts_marques_moy"),
            buts_encaisses_dom=stats_dom.get("buts_encaisses_moy"),
            buts_marques_ext=stats_ext.get("buts_marques_moy"),
            buts_encaisses_ext=stats_ext.get("buts_encaisses_moy"),
        )
        db.add(match)
        db.flush()
        count += 1

    db.commit()
    logger.info(f"{count} nouveaux matchs insérés")
    return count


def seed_demo(db: Session):
    """Données de démo UNIQUEMENT si pas de clé API."""
    if db.query(Match).count() > 0:
        return
    logger.info("Chargement données démo...")
    today = date.today().strftime("%Y-%m-%d")
    tomorrow = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")
    demos = [
        ("Paris Saint-Germain", "Olympique Marseille", "Ligue 1", today, "21:00", 1, 3, 75, 62, "WWWDW", "LWDWL", 2.3, 0.8, 0.9, 1.8, 1.45, 4.20, 6.00),
        ("Real Madrid", "FC Barcelona", "La Liga", today, "21:00", 2, 1, 80, 78, "WWWWL", "WWDWW", 2.6, 0.7, 2.4, 0.9, 1.80, 3.60, 4.20),
        ("Manchester City", "Arsenal", "Premier League", tomorrow, "17:30", 1, 2, 72, 70, "WDWWW", "WWWDW", 2.1, 0.9, 1.9, 1.0, 1.65, 3.80, 5.00),
        ("Bayern Munich", "Borussia Dortmund", "Bundesliga", tomorrow, "18:30", 1, 3, 68, 55, "WWLWW", "DWWLW", 2.8, 1.1, 1.9, 1.4, 1.55, 4.00, 5.50),
    ]
    for i, (dom, ext, comp, d, heure, rd, re, pd, pe, fd, fe, bmd, bed, bme, bee, c1, cn, c2) in enumerate(demos):
        match = Match(
            api_id=9000+i, competition=comp, competition_id=61,
            saison="2024", journee=str(20+i),
            equipe_dom=dom, equipe_dom_id=1000+i, equipe_dom_logo="",
            equipe_ext=ext, equipe_ext_id=2000+i, equipe_ext_logo="",
            date_match=d, heure=heure, stade="Stade démo", statut="NS",
            rang_dom=rd, rang_ext=re, points_dom=pd, points_ext=pe,
            forme_dom=fd, forme_ext=fe,
            buts_marques_dom=bmd, buts_encaisses_dom=bed,
            buts_marques_ext=bme, buts_encaisses_ext=bee,
            cote_1=c1, cote_n=cn, cote_2=c2,
        )
        db.add(match)
    db.commit()
    logger.info("Démo OK")


def initialize_app(db: Session):
    from config.settings import settings

    if settings.FOOTBALL_API_KEY and settings.FOOTBALL_API_KEY.strip():
        logger.info(f"Clé API-Football détectée — synchronisation en cours...")
        # Supprimer les vieilles démos (api_id >= 9000) si elles existent
        db.query(Match).filter(Match.api_id >= 9000).delete()
        db.commit()
        ok = sync_matchs(db)
        if ok == 0:
            logger.warning("API-Football n'a retourné aucun match pour les 3 prochains jours")
        else:
            logger.info(f"{ok} vrais matchs chargés depuis API-Football")
    else:
        logger.warning("Pas de FOOTBALL_API_KEY — données de démo chargées")
        seed_demo(db)
