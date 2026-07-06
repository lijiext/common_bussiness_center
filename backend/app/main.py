"""应用入口：组装中间件、异常处理器、路由与 OpenAPI 文档。

启动：uvicorn app.main:app --reload
文档：http://localhost:8000/docs
"""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.core.audit import AuditMiddleware
from app.core.config import settings
from app.core.exceptions import BizError, ErrorCode

logger = logging.getLogger("app")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description=(
        "企业级前后端分离开发模板 · FastAPI 三层架构\n\n"
        "- 统一响应结构：`{code, message, data}`，code=0 表示成功\n"
        "- 认证：`POST /api/v1/auth/login` 获取 token，请求头 `Authorization: Bearer <token>`\n"
        "- 错误码定义见 `app/core/exceptions.py`"
    ),
    version="1.0.0",
    docs_url="/docs" if settings.ENV != "prod" else None,   # 生产环境关闭交互文档
    redoc_url="/redoc" if settings.ENV != "prod" else None,
    openapi_url="/openapi.json" if settings.ENV != "prod" else None,
)

# 中间件按“后添加先执行”排列：CORS 最外层
app.add_middleware(AuditMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- 全局异常处理：任何异常都收敛为统一响应结构 ----------
@app.exception_handler(BizError)
async def biz_error_handler(request: Request, exc: BizError):
    return JSONResponse(
        status_code=exc.http_status,
        content={"code": exc.code, "message": exc.message, "data": None},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(x) for x in first.get("loc", []) if x != "body")
    message = f"参数校验失败：{field} {first.get('msg', '')}".strip()
    return JSONResponse(
        status_code=422,
        content={"code": ErrorCode.PARAM_ERROR, "message": message, "data": exc.errors()},
    )


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": ErrorCode.OPERATION_FAILED, "message": str(exc.detail), "data": None},
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    # 未预期异常：完整堆栈进日志，用户只看到通用提示（不泄露内部细节）
    logger.exception("unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"code": ErrorCode.INTERNAL_ERROR, "message": "服务器开小差了，请稍后重试", "data": None},
    )


@app.get("/health", tags=["监控"], summary="健康检查")
def health():
    return {"status": "ok", "env": settings.ENV}


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
