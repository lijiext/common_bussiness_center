"""统一响应结构。

所有接口返回 {"code": 0, "message": "ok", "data": ...}：
- code = 0 表示成功，非 0 为 ErrorCode 中定义的业务错误码；
- 前端 axios 拦截器只需判断 code 即可统一处理错误提示。

泛型 ApiResponse[T] 会体现在 OpenAPI 文档中，让调用方看到真实的 data 结构。
"""
from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    code: int = 0
    message: str = "ok"
    data: T | None = None


def ok(data: T = None, message: str = "ok") -> ApiResponse[T]:
    return ApiResponse(code=0, message=message, data=data)
