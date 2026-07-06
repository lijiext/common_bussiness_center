"""文件上传下载接口。"""
from urllib.parse import quote

from fastapi import APIRouter, UploadFile
from fastapi.responses import FileResponse

from app.core.deps import CurrentUser, DbSession, require_perms
from app.core.response import ApiResponse, ok
from app.schemas.system import FileOut
from app.services.file_service import file_service

router = APIRouter(prefix="/files", tags=["文件"])


@router.post(
    "/upload", summary="上传文件",
    response_model=ApiResponse[FileOut],
    dependencies=[require_perms("common:file:upload")],
)
def upload_file(file: UploadFile, db: DbSession, current_user: CurrentUser):
    return ok(file_service.save(db, file, current_user.id))


@router.get(
    "/{file_id}/download", summary="下载文件",
    dependencies=[require_perms("common:file:download")],
    response_class=FileResponse,
)
def download_file(file_id: int, db: DbSession):
    path, record = file_service.get_for_download(db, file_id)
    # RFC 5987：文件名含中文时用 filename* 编码
    disposition = f"attachment; filename*=UTF-8''{quote(record.original_name)}"
    return FileResponse(
        path,
        media_type=record.content_type,
        headers={"Content-Disposition": disposition},
    )
