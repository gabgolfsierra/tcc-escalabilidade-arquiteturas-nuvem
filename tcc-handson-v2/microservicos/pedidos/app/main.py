import hashlib
import json
import random
import secrets
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="Pedidos")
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


def _ordenar_dataset(tamanho: int = 1000):
    lista = [random.random() for _ in range(tamanho)]
    lista.sort()
    return len(lista)


@app.get("/health")
def health():
    return {"status": "ok", "servico": "pedidos"}


@app.get("/pedidos")
def listar():
    payload = _gerar_payload(30)
    serializado = json.dumps(payload)
    _ordenar_dataset(500)
    return {"total": len(payload), "size_bytes": len(serializado)}


@app.post("/pedidos")
def criar():
    payload = _gerar_payload(50)
    serializado = json.dumps(payload)
    hash_validacao = _hash_intensivo(serializado, rounds=150)
    return {"id": random.randint(1000, 9999), "hash": hash_validacao[:16]}
