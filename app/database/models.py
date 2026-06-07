from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean
from datetime import datetime
from app.database.database import Base


class Match(Base):
    __tablename__ = "matches"

    id = Column(Integer, primary_key=True, index=True)
    api_id = Column(Integer, unique=True, index=True)   # ID depuis api-football
    competition = Column(String)                         # Ligue 1, Champions League...
    competition_id = Column(Integer)
    saison = Column(String)
    journee = Column(Integer)

    # Équipes
    equipe_dom = Column(String)
    equipe_dom_id = Column(Integer)
    equipe_dom_logo = Column(String)
    equipe_ext = Column(String)
    equipe_ext_id = Column(Integer)
    equipe_ext_logo = Column(String)

    # Date/lieu
    date_match = Column(String)
    heure = Column(String)
    stade = Column(String)

    # Résultat réel (rempli après le match)
    score_dom = Column(Integer, nullable=True)
    score_ext = Column(Integer, nullable=True)
    statut = Column(String, default="NS")   # NS=Not Started, FT=Finished, LIVE...

    # Stats récupérées pour l'IA
    # Forme domicile (5 derniers matchs ex: "WDWLW")
    forme_dom = Column(String)
    forme_ext = Column(String)
    # Classement
    rang_dom = Column(Integer)
    rang_ext = Column(Integer)
    points_dom = Column(Integer)
    points_ext = Column(Integer)
    # Buts
    buts_marques_dom = Column(Float)   # moyenne par match
    buts_encaisses_dom = Column(Float)
    buts_marques_ext = Column(Float)
    buts_encaisses_ext = Column(Float)
    # Cotes bookmaker (si dispo)
    cote_1 = Column(Float)
    cote_n = Column(Float)
    cote_2 = Column(Float)

    # Prédiction IA
    prediction_json = Column(Text)          # JSON complet
    prediction_resultat = Column(String)    # "1", "N", "2"
    prediction_confiance = Column(Float)
    prediction_score = Column(String)       # ex: "2-1"
    prediction_faite = Column(Boolean, default=False)
    prediction_correcte = Column(Boolean, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
