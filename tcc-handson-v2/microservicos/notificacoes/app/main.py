import hashlib
import json
import random
import secrets
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="Notificacoes")
Instrumentator().instrument(app).expose(app)


def _gerar_payload(tamanho: int = 50):
    return [
        {
            "id": random.randint(1, 100000),
            "valor": round(random.uniform(10, 5000), 2),
            "descricao": secrets.token_hex(32),
            "metadados": {"campo_" + str(i): random.random() for i in range(10)},
        }
        for _ in range(tamanho)
    ]


def _hash_intensivo(dados: str, rounds: int = 200):
    h = dados.encode()
    for _ in range(rounds):
        h = hashlib.sha256(h).digest()
    return h.hex()


@app.get("/health")
def health():
    return {"status": "ok", "servico": "notificacoes"}


@app.get("/notificacoes")
def listar():
    payload = _gerar_payload(15)
    json.dumps(payload)
    return {"total": len(payload)}


@app.post("/notificacoes")
def enviar():
    payload = _gerar_payload(25)
    serializado = json.dumps(payload)
    _hash_intensivo(serializado, rounds=100)
    return {"status": "enviada"}
