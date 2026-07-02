import hashlib
import json
import random
import secrets
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="Pagamentos")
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
    return {"status": "ok", "servico": "pagamentos"}


@app.get("/pagamentos")
def listar():
    payload = _gerar_payload(20)
    json.dumps(payload)
    _ordenar_dataset(800)
    return {"total": len(payload)}


@app.post("/pagamentos")
def processar():
    payload = _gerar_payload(40)
    serializado = json.dumps(payload)
    hash_validacao = _hash_intensivo(serializado, rounds=300)
    _ordenar_dataset(1000)
    return {"status": "aprovado", "hash": hash_validacao[:16]}
