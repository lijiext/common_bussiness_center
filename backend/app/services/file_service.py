"""文件上传下载服务。

安全要点：
- 扩展名白名单 + 大小上限（配置化）；
- 磁盘文件名用 UUID，杜绝路径穿越与文件名注入；
- 记录 sha256，支持内容去重（秒传）；
- 下载时通过数据库记录寻址，不接受客户端传路径。
"""
import hashlib
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BizError, ErrorCode, NotFoundError
from app.models.system import UploadedFile
from app.repositories.system_repo import file_repo
from app.schemas.system import FileOut

CHUNK_SIZE = 1024 * 1024


class FileService:
    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def save(self, db: Session, upload: UploadFile, uploader_id: int) -> FileOut:
        suffix = Path(upload.filename or "").suffix.lower()
        if suffix not in settings.UPLOAD_ALLOWED_EXTENSIONS:
            raise BizError(ErrorCode.FILE_TYPE_NOT_ALLOWED, f"不支持的文件类型：{suffix or '未知'}")

        stored_name = f"{uuid.uuid4().hex}{suffix}"
        target = self.upload_dir / stored_name
        max_bytes = settings.UPLOAD_MAX_SIZE_MB * 1024 * 1024

        sha256 = hashlib.sha256()
        size = 0
        try:
            with target.open("wb") as f:
                while chunk := upload.file.read(CHUNK_SIZE):
                    size += len(chunk)
                    if size > max_bytes:
                        raise BizError(
                            ErrorCode.FILE_TOO_LARGE,
                            f"文件超过大小限制（{settings.UPLOAD_MAX_SIZE_MB}MB）",
                        )
                    sha256.update(chunk)
                    f.write(chunk)
        except BizError:
            target.unlink(missing_ok=True)
            raise

        record = UploadedFile(
            original_name=upload.filename or stored_name,
            stored_name=stored_name,
            content_type=upload.content_type or "application/octet-stream",
            size=size,
            sha256=sha256.hexdigest(),
            uploader_id=uploader_id,
        )
        file_repo.create(db, record)
        db.commit()
        return self._to_out(record)

    def get_for_download(self, db: Session, file_id: int) -> tuple[Path, UploadedFile]:
        record = file_repo.get(db, file_id)
        if record is None:
            raise NotFoundError("文件不存在")
        path = self.upload_dir / record.stored_name
        if not path.is_file():
            raise NotFoundError("文件已丢失，请联系管理员")
        return path, record

    def _to_out(self, record: UploadedFile) -> FileOut:
        out = FileOut.model_validate(record)
        out.url = f"{settings.API_V1_PREFIX}/files/{record.id}/download"
        return out


file_service = FileService()
