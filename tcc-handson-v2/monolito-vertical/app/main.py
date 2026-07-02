"""
Monolito - aplicacao com carga de trabalho real
Cada endpoint executa operacoes computacionais que estressam CPU e memoria.
"""
import hashlib
import json
import random
import secrets
import time
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="Monolito")
Instrumentator().instrument(app).expose(app)


def _gerar_payload(tamanho: int = 50) -> list:
    """Gera lista de objetos para serializar."""
    return [
        {
            "id": random.randint(1, 100000),
            "valor": round(random.uniform(10, 5000), 2),
            "descricao": secrets.token_hex(32),
            "metadados": {"campo_" + str(i): random.random() for i in range(10)},
        }
        for _ in range(tamanho)
    ]


def _hash_intensivo(dados: str, rounds: int = 200) -> str:
    """Hash SHA-256 iterativo - simula validacao criptografica."""
    h = dados.encode()
    for _ in range(rounds):
        h = hashlib.sha256(h).digest()
    return h.hex()


def _ordenar_dataset(tamanho: int = 1000) -> int:
    """Gera e ordena lista - estressa CPU sem alocar muita memoria."""
    lista = [random.random() for _ in range(tamanho)]
    lista.sort()
    return len(lista)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/pedidos")
def listar_pedidos():
    payload = _gerar_payload(30)
    serializado = json.dumps(payload)
    _ordenar_dataset(500)
    return {"total": len(payload), "size_bytes": len(serializado)}


@app.post("/pedidos")
def criar_pedido():
    payload = _gerar_payload(50)
    serializado = json.dumps(payload)
    hash_validacao = _hash_intensivo(serializado, rounds=150)
    return {"id": random.randint(1000, 9999), "hash": hash_validacao[:16]}


@app.get("/pagamentos")
def listar_pagamentos():
    payload = _gerar_payload(20)
    json.dumps(payload)
    _ordenar_dataset(800)
    return {"total": len(payload)}


@app.post("/pagamentos")
def processar_pagamento():
    payload = _gerar_payload(40)
    serializado = json.dumps(payload)
    hash_validacao = _hash_intensivo(serializado, rounds=300)
    _ordenar_dataset(1000)
    return {"status": "aprovado", "hash": hash_validacao[:16]}


@app.get("/notificacoes")
def listar_notificacoes():
    payload = _gerar_payload(15)
    json.dumps(payload)
    return {"total": len(payload)}


@app.post("/notificacoes")
def enviar_notificacao():
    payload = _gerar_payload(25)
    serializado = json.dumps(payload)
    _hash_intensivo(serializado, rounds=100)
    return {"status": "enviada"}
