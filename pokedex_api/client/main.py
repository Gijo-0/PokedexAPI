import requests
import os

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

def list_pokemons(limit=20, offset=0):
    try:
        resp = requests.get(f"{API_URL}/pokemons", params={"limit": limit, "offset": offset}, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        print("Erro ao conectar com a API:", e)
        return None  # Retorna None se der erro
    data = resp.json()
    results = data.get("results", [])
    total = data.get("count", 0)
    print(f"\nMostrando pokémons {offset + 1}-{offset + len(results)} de {total}")
    for item in results:
        print(f"  {item.get('id'):4}  {item.get('name').capitalize()}")
    print("\nUse o ID ou nome para ver detalhes (ex: 25 ou pikachu)")
    return {"offset": offset, "limit": limit, "count": total, "results_len": len(results)}

def show_pokemon(id_or_name):
    try:
        resp = requests.get(f"{API_URL}/pokemons/{id_or_name}", params={"moves_limit": 50}, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        print("Erro ao obter detalhes:", e)
        return
    data = resp.json()
    print(f"\n=== {data.get('name')} (#{data.get('id')}) ===")
    print("Tipos:", ", ".join([t.capitalize() for t in data.get("types", [])]))
    print("\nBase Stats:")
    for k, v in data.get("base_stats", {}).items():
        print(f"  {k}: {v}")
    print("\nDefensive overview (attacking_type: multiplier - label):")
    defensive = data.get("defensive", {})
    important = {k:v for k,v in defensive.items() if v["multiplier"] != 1.0}
    if not important:
        print("  Todas neutrals")
    else:
        for atk, info in sorted(important.items(), key=lambda x: -x[1]["multiplier"]):
            print(f"  {atk.capitalize():10} : {info['multiplier']} -> {info['label']}")
    print("\nLearnset (first 50 moves reported by PokeAPI):")
    moves = data.get("learnset", [])
    for m in moves[:30]:
        name = m.get("name")
        lvl = None
        method = None
        for d in m.get("version_details", []):
            if d.get("move_learn_method") == "level-up":
                lvl = d.get("level_learned_at")
                method = "level-up"
                break
            if method is None and d.get("move_learn_method"):
                method = d.get("move_learn_method")
        if lvl:
            print(f"  - {name} (level {lvl})")
        elif method:
            print(f"  - {name} ({method})")
        else:
            print(f"  - {name}")
    sprites = data.get("sprites") or {}
    front = sprites.get("front_default")
    if front:
        print("\nSprite (front):", front)

def main():
    print("Pokédex Client (proxy) - conectando em", API_URL)
    offset = 0
    limit = 100  # agora mostra 100 pokémons por página (nos primeiros testes eu fiz com apenas 20 porem eu achei muito pouco exibir 20 por 20 de mais de 1000 pokémons)
    total_count = None

    while True:
        cmd = input("\nComandos: list, show <id|name>, next, prev, quit\n> ").strip()
        if not cmd:
            continue
        parts = cmd.split()
        if parts[0] == "quit":
            break
        elif parts[0] == "list":
            result = list_pokemons(limit=limit, offset=offset)
            if result:
                total_count = result["count"]
        elif parts[0] == "next":
            if total_count is not None and offset + limit >= total_count:
                print("Você já chegou ao fim da lista!")
            else:
                offset += limit
                result = list_pokemons(limit=limit, offset=offset)
                if result:
                    total_count = result["count"]
        elif parts[0] == "prev":
            if offset == 0:
                print("Você já está no início da lista!")
            else:
                offset = max(0, offset - limit)
                result = list_pokemons(limit=limit, offset=offset)
                if result:
                    total_count = result["count"]
        elif parts[0] == "show" and len(parts) > 1:
            show_pokemon(parts[1])
        else:
            print("Comando não reconhecido.")


if __name__ == "__main__":
    main()
