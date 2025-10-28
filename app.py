from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from uuid import uuid4
from datetime import datetime

app = FastAPI(title="TravelApp API", version="1.0.0")

ROUTES: Dict[str, dict] = {}
FAVORITES: Dict[str, List[str]] = {"demo": []}
FEEDBACKS: List[dict] = []
STATS: Dict[str, int] = {}

class GenerateRouteRequest(BaseModel):
    filter: str = Field(..., min_length=2)

class Route(BaseModel):
    id: str
    title: str
    places: List[str]
    description: str
    created_at: datetime
    filter: str

class FavoriteRequest(BaseModel):
    routeId: str

class FeedbackRequest(BaseModel):
    routeId: str
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = ""

def generate_description(filter: str, places: List[str]) -> str:
    return f"Маршрут по теме «{filter}»: " + ", ".join(places)

@app.get("/health")
def health():
    return {"status": "ok", "time": datetime.utcnow().isoformat()}

@app.get("/routes", response_model=List[Route])
def list_routes(filter: Optional[str] = None, limit: int = 20):
    values = list(ROUTES.values())
    if filter:
        values = [r for r in values if r["filter"] == filter]
    return values[: max(1, min(limit, 100))]

@app.post("/routes/generate", response_model=Route)
def generate_route(payload: GenerateRouteRequest):
    candidates = {
        "art": ["Галерея современного искусства", "Музей авангарда", "ART-кластер"],
        "history": ["Городской музей", "Исторический комплекс", "Старинная усадьба"],
        "design": ["Центр дизайна", "Мастерская плаката", "Музей плаката"],
    }
    places = candidates.get(payload.filter.lower(), ["Музей", "Галерея", "Креативное пространство"])
    rid = str(uuid4())
    route = {
        "id": rid,
        "title": f"Маршрут: {payload.filter.capitalize()}",
        "places": places,
        "description": generate_description(payload.filter, places),
        "created_at": datetime.utcnow(),
        "filter": payload.filter.lower(),
    }
    ROUTES[rid] = route
    STATS[route["filter"]] = STATS.get(route["filter"], 0) + 1
    return route

@app.get("/routes/{route_id}", response_model=Route)
def get_route(route_id: str):
    if route_id not in ROUTES:
        raise HTTPException(404, "Route not found")
    return ROUTES[route_id]

@app.post("/favorites")
def add_favorite(payload: FavoriteRequest, user_id: str = "demo"):
    if payload.routeId not in ROUTES:
        raise HTTPException(404, "Route not found")
    FAVORITES.setdefault(user_id, [])
    if payload.routeId in FAVORITES[user_id]:
        return {"status": "exists"}
    FAVORITES[user_id].append(payload.routeId)
    return {"status": "added", "routeId": payload.routeId}

@app.get("/favorites", response_model=List[Route])
def list_favorites(user_id: str = "demo"):
    ids = FAVORITES.get(user_id, [])
    return [ROUTES[i] for i in ids if i in ROUTES]

@app.post("/feedback")
def add_feedback(payload: FeedbackRequest, user_id: str = "demo"):
    if payload.routeId not in ROUTES:
        raise HTTPException(404, "Route not found")
    fb = {
        "id": str(uuid4()),
        "routeId": payload.routeId,
        "user_id": user_id,
        "rating": payload.rating,
        "comment": payload.comment,
        "created_at": datetime.utcnow().isoformat()
    }
    FEEDBACKS.append(fb)
    return {"status": "ok", "feedbackId": fb["id"]}

@app.get("/stats")
def stats():
    return {"filters": STATS, "feedback_count": len(FEEDBACKS)}
