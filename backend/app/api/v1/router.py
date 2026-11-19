from fastapi import APIRouter

from app.api.v1 import admin, air_quality, auth, chat, cities, dashboard, hazards, map_routes, notifications, reports, watchpoints

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(cities.router, prefix="/cities", tags=["cities"])
api_router.include_router(air_quality.router, prefix="/air-quality", tags=["air-quality"])
api_router.include_router(hazards.router, prefix="/hazards", tags=["hazards"])
api_router.include_router(map_routes.router, prefix="/map", tags=["map"])
api_router.include_router(watchpoints.router, prefix="/watchpoints", tags=["watchpoints"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
