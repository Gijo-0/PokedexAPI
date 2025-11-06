# Pokédex API – Mini Projeto (FastAPI proxy + Requests client)

Este projeto implementa uma **API proxy** que consulta a **PokeAPI** e expõe endpoints próprios,
além de um cliente em Python que consome esses endpoints.

## Estrutura
```
pokedex_api/
│
├── README.md
├── requirements.txt
│
├── server/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   └── .env.example
│
└── client/
    ├── main.py
    └── .env.example
```

## Funcionalidades do servidor
- `GET /pokemons?limit=20&offset=0` — lista pokémons (id, name) com paginação
- `GET /pokemons/{id_or_name}` — retorna detalhes enriquecidos:
  - id, name, types
  - base_stats
  - defensive multipliers para todos os tipos atacantes (label: super_effective / resisted / immune / neutral)
  - learnset (moves, com detalhes de método e nível quando disponível)
  - sprites

O servidor consulta a **PokeAPI** em tempo real e transforma os dados para seu cliente.

## Como executar

1. Instale dependências:
```bash
pip install -r requirements.txt
```

2. Rodar o servidor:
```bash
uvicorn server.app.main:app --reload
```

3. Rodar o cliente (em outra aba/terminal):
```bash
python client/main.py
```

