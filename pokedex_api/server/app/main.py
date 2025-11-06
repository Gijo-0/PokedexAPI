import requests
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import os

POKEAPI_BASE = os.getenv("POKEAPI_BASE", "https://pokeapi.co/api/v2")

app = FastAPI(title="Pokédex Proxy API", description="Proxy API that fetches data from PokeAPI and enriches it", version="1.0")

# Type effectiveness chart (attacking_type -> defending_type -> multiplier)
# Values based on standard Pokémon type chart (multipliers: 0, 0.5, 1, 2)
TYPE_CHART: Dict[str, Dict[str, float]] = {
    "normal":   {"rock":0.5, "ghost":0.0, "steel":0.5},
    "fighting": {"normal":2, "flying":0.5, "poison":0.5, "rock":2, "bug":0.5, "psychic":0.5, "ghost":0, "dark":2, "steel":2, "fairy":0.5},
    "flying":   {"fighting":2, "rock":0.5, "bug":2, "electric":0.5, "grass":2, "steel":0.5},
    "poison":   {"poison":0.5, "ground":0.5, "rock":0.5, "ghost":0.5, "steel":0, "grass":2, "fairy":2},
    "ground":   {"flying":0, "poison":2, "rock":2, "bug":0.5, "steel":2, "fire":2, "grass":0.5, "electric":2},
    "rock":     {"fighting":0.5, "flying":2, "ground":0.5, "bug":2, "steel":0.5, "fire":2, "ice":2},
    "bug":      {"fighting":0.5, "flying":0.5, "poison":0.5, "ghost":0.5, "steel":0.5, "fire":0.5, "grass":2, "psychic":2, "dark":2, "fairy":0.5},
    "ghost":    {"normal":0, "psychic":2, "ghost":2, "dark":0.5},
    "steel":    {"rock":2, "steel":0.5, "fire":0.5, "water":0.5, "electric":0.5, "ice":2, "fairy":2},
    "fire":     {"rock":0.5, "bug":2, "steel":2, "fire":0.5, "water":0.5, "grass":2, "ice":2, "fairy":1},
    "water":    {"rock":2, "ground":2, "fire":2, "water":0.5, "grass":0.5, "dragon":0.5},
    "grass":    {"flying":0.5, "poison":0.5, "ground":2, "rock":2, "bug":0.5, "steel":0.5, "fire":0.5, "water":2, "grass":0.5, "dragon":0.5},
    "electric": {"flying":2, "ground":0, "water":2, "grass":0.5, "electric":0.5, "dragon":0.5},
    "psychic":  {"fighting":2, "poison":2, "psychic":0.5, "dark":0, "steel":0.5},
    "ice":      {"flying":2, "ground":2, "steel":0.5, "fire":0.5, "water":0.5, "grass":2, "dragon":2},
    "dragon":   {"dragon":2, "steel":0.5, "fairy":0},
    "dark":     {"fighting":0.5, "ghost":2, "psychic":2, "dark":0.5, "fairy":0.5},
    "fairy":    {"fighting":2, "poison":0.5, "steel":0.5, "fire":0.5, "dragon":2, "dark":2},
}

def compute_defensive_multipliers(def_types: List[str]) -> Dict[str, Dict[str, Any]]:
    """
    For each attacking type in TYPE_CHART, compute the overall multiplier when attacking
    a Pokémon with types in def_types (list of type names in lowercase).
    Returns dict: attacking_type -> {"multiplier": float, "label": str}
    """
    results = {}
    attacking_types = list(TYPE_CHART.keys())
    for atk in attacking_types:
        multiplier = 1.0
        for d in def_types:
            d = d.lower()
            # default multiplier is 1 unless specified
            m = TYPE_CHART.get(atk, {}).get(d, 1.0)
            multiplier *= m
        if multiplier == 0:
            label = "immune"
        elif multiplier > 1:
            label = "super_effective"
        elif multiplier < 1:
            label = "resisted"
        else:
            label = "neutral"
        results[atk] = {"multiplier": multiplier, "label": label}
    return results

def fetch_pokeapi(path: str):
    url = f"{POKEAPI_BASE.rstrip('/')}/{path.lstrip('/')}"
    resp = requests.get(url, timeout=10)
    if resp.status_code != 200:
        raise HTTPException(status_code=resp.status_code, detail=f"PokeAPI error: {resp.text}")
    return resp.json()

@app.get("/")
def home():
    return {"message": "Pokédex Proxy API - use /pokemons and /pokemons/{id_or_name}"}

@app.get("/pokemons")
def list_pokemons(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    """
    Lists Pokémon (id and name) using PokeAPI's /pokemon endpoint with pagination.
    """
    data = fetch_pokeapi(f"pokemon?limit={limit}&offset={offset}")
    results = []
    for item in data.get("results", []):
        # item has name and url; extract id from url
        url = item.get("url", "")
        # url like https://.../pokemon/{id}/
        try:
            pid = int(url.rstrip("/").split("/")[-1])
        except Exception:
            pid = None
        results.append({"id": pid, "name": item.get("name")})
    return {"count": data.get("count", len(results)), "results": results}

@app.get("/pokemons/{id_or_name}")
def pokemon_details(id_or_name: str, moves_limit: Optional[int] = Query(50, ge=1, le=200)):
    """
    Returns enriched details for a Pokémon:
    - id, name, types
    - base stats
    - defensive multipliers (for all attacking types)
    - learnset (first N moves with version details)
    """
    data = fetch_pokeapi(f"pokemon/{id_or_name.lower()}")
    # Basic info
    pk_id = data.get("id")
    name = data.get("name", "").capitalize()
    types = [t["type"]["name"] for t in data.get("types", [])]  # e.g., ['grass', 'poison']
    stats = {s["stat"]["name"]: s["base_stat"] for s in data.get("stats", [])}
    # Moves: collect with version details
    moves = []
    for m in data.get("moves", [])[:moves_limit]:
        mv = m.get("move", {})
        mv_name = mv.get("name")
        # collect version_group_details (may include learn method and level)
        details = []
        for d in m.get("version_group_details", []):
            details.append({
                "move_learn_method": d.get("move_learn_method", {}).get("name"),
                "level_learned_at": d.get("level_learned_at"),
                "version_group": d.get("version_group", {}).get("name")
            })
        moves.append({"name": mv_name, "version_details": details})
    # Defensive multipliers
    defensive = compute_defensive_multipliers([t.lower() for t in types])
    # Sprites
    sprites = data.get("sprites", {})
    return {
        "id": pk_id,
        "name": name,
        "types": types,
        "base_stats": stats,
        "defensive": defensive,
        "learnset": moves,
        "sprites": sprites
    }
