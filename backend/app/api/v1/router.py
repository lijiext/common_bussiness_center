"""v1 路由聚合：新模块在此注册。"""
from fastapi import APIRouter

from app.api.v1 import audit, auth, crm, files, roles, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(roles.router)
api_router.include_router(audit.router)
api_router.include_router(files.router)
api_router.include_router(crm.router)
