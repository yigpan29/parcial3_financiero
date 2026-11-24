"""Aplicacion FastAPI del sistema de analisis financiero Altamira.

Uso local, sin autenticacion (decision 34 del PRD). El backend es la unica
fuente de verdad de los calculos.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import api_router
from .engine import CALC_VERSION

app = FastAPI(
    title="Sistema de analisis financiero - Industrias Plasticas Altamira",
    version=CALC_VERSION,
    description=(
        "Captura, clasificacion y analisis de estados financieros. Todos los "
        "resultados se calculan a partir de los datos de entrada."
    ),
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

# Uso local: la interfaz se sirve desde el contenedor web y consume /api.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.exception_handler(LookupError)
async def lookup_error_handler(_request: Request, exc: LookupError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ValueError)
async def value_error_handler(_request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.get("/", include_in_schema=False)
def root() -> dict:
    return {
        "name": "Sistema de analisis financiero Altamira",
        "api": "/api/docs",
        "version_calculo": CALC_VERSION,
    }
