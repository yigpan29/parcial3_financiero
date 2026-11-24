"""Routers de la API."""

from fastapi import APIRouter

from . import admin, analysis, catalog, data, exports

api_router = APIRouter()
api_router.include_router(admin.router)
api_router.include_router(catalog.router)
api_router.include_router(data.router)
api_router.include_router(analysis.router)
api_router.include_router(exports.router)

__all__ = ["api_router"]
