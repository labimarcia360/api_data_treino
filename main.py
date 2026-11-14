import os
from contextlib import asynccontextmanager

import joblib
import numpy as np
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

CAMINHO_MODELO = os.getenv("MODELO_PATH", "modelo.joblib")
estado = {}


class ModeloFalso:
    """Substituto usado enquanto o modelo real não existe."""

    def predict_proba(self, X):
        return np.array([[0.90, 0.05, 0.05] for _ in X])


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Carrega o modelo uma única vez, na inicialização.
    if os.path.exists(CAMINHO_MODELO):
        estado.update(joblib.load(CAMINHO_MODELO))
    else:
        estado.update(
            {
                "modelo": ModeloFalso(),
                "classes": ["setosa", "versicolor", "virginica"],
                "versao": "mock",
            }
        )
    yield
    estado.clear()


app = FastAPI(title="API de Predição", lifespan=lifespan)

# Em produção, troque "*" pelo endereço real do seu frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Entrada(BaseModel):
    comprimento_sepala: float = Field(..., ge=0)
    largura_sepala: float = Field(..., ge=0)
    comprimento_petala: float = Field(..., ge=0)
    largura_petala: float = Field(..., ge=0)


class Resposta(BaseModel):
    classe: str
    probabilidade: float
    modelo: str


@app.get("/health")
def health():
    return {"status": "ok", "modelo": estado["versao"]}


@app.post("/predict", response_model=Resposta)
def predict(d: Entrada):
    # A ordem das colunas deve ser a mesma usada no treino.
    X = [[d.comprimento_sepala, d.largura_sepala,
          d.comprimento_petala, d.largura_petala]]
    probs = estado["modelo"].predict_proba(X)[0]
    idx = int(np.argmax(probs))
    return Resposta(
        classe=estado["classes"][idx],
        probabilidade=round(float(probs[idx]), 4),
        modelo=estado["versao"],
    )
