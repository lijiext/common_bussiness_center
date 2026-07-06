"""业务异常与统一错误码。

约定：
- 业务层遇到可预期的失败（参数不合法、记录不存在、权限不足…）时抛出 BizError，
  由全局异常处理器统一转换为 {code, message, data} 响应，HTTP 状态码保持 200
  （鉴权失败除外，返回 401/403 以便前端拦截器统一处理）。
- 错误码分段管理，避免各模块随意造码。
"""
from enum import IntEnum


class ErrorCode(IntEnum):
    OK = 0

    # 1xxx 通用
    PARAM_ERROR = 1001          # 参数校验失败
    NOT_FOUND = 1002            # 资源不存在
    DUPLICATE = 1003            # 资源已存在 / 唯一约束冲突
    OPERATION_FAILED = 1004     # 操作失败（兜底业务错误）

    # 2xxx 认证与授权
    UNAUTHORIZED = 2001         # 未登录或 token 无效
    TOKEN_EXPIRED = 2002        # token 过期
    FORBIDDEN = 2003            # 已登录但无权限
    BAD_CREDENTIALS = 2004      # 用户名或密码错误
    ACCOUNT_DISABLED = 2005     # 账号被禁用
    ACCOUNT_LOCKED = 2006       # 登录失败次数过多，账号临时锁定

    # 3xxx 文件
    FILE_TOO_LARGE = 3001
    FILE_TYPE_NOT_ALLOWED = 3002

    # 5xxx 系统
    INTERNAL_ERROR = 5000


class BizError(Exception):
    """可预期的业务异常。message 面向最终用户，可直接展示。"""

    def __init__(self, code: ErrorCode, message: str, *, http_status: int = 200):
        self.code = code
        self.message = message
        self.http_status = http_status
        super().__init__(message)


class NotFoundError(BizError):
    def __init__(self, message: str = "资源不存在"):
        super().__init__(ErrorCode.NOT_FOUND, message)


class DuplicateError(BizError):
    def __init__(self, message: str = "资源已存在"):
        super().__init__(ErrorCode.DUPLICATE, message)


class AuthError(BizError):
    """认证失败：返回 HTTP 401，前端拦截器据此跳转登录页。"""

    def __init__(self, message: str = "未登录或登录已过期", code: ErrorCode = ErrorCode.UNAUTHORIZED):
        super().__init__(code, message, http_status=401)


class PermissionDeniedError(BizError):
    """鉴权失败：返回 HTTP 403。"""

    def __init__(self, message: str = "没有操作权限"):
        super().__init__(ErrorCode.FORBIDDEN, message, http_status=403)
