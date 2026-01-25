import uuid
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from pydantic import BaseModel

app = FastAPI(title="Personal Dietitian API")

# 图片上传目录
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# 配置常量
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
MIN_FILE_SIZE = 1024  # 1KB 最小文件大小

# 文件类型魔数签名 (Magic Bytes)
IMAGE_SIGNATURES = {
    "jpeg": [
        b"\xff\xd8\xff\xe0",  # JPEG JFIF
        b"\xff\xd8\xff\xe1",  # JPEG EXIF
        b"\xff\xd8\xff\xee",  # JPEG
        b"\xff\xd8\xff\xdb",  # JPEG
    ],
    "png": [
        b"\x89PNG\r\n\x1a\n",  # PNG
    ],
}

EXT_TYPE_MAP = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png"}


# ============ 响应模型 ============
class ValidationErrorCode(str, Enum):
    """验证错误码"""
    FILE_EMPTY = "FILE_EMPTY"
    FILE_TOO_SMALL = "FILE_TOO_SMALL"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    INVALID_EXTENSION = "INVALID_EXTENSION"
    INVALID_CONTENT = "INVALID_CONTENT"
    EXTENSION_MISMATCH = "EXTENSION_MISMATCH"


class ValidationError(BaseModel):
    """验证错误详情"""
    code: ValidationErrorCode
    message: str
    field: str = "file"
    details: dict | None = None


class ValidationResponse(BaseModel):
    """验证失败响应"""
    success: bool = False
    error: ValidationError


class UploadSuccessResponse(BaseModel):
    """上传成功响应"""
    success: bool = True
    message: str = "图片上传成功"
    data: dict


# ============ 验证结果 ============
@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    error: ValidationError | None = None
    detected_type: str | None = None


def format_size(size_bytes: int) -> str:
    """格式化文件大小为可读字符串"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.2f} MB"


# ============ 验证函数 ============
def validate_file_size(content: bytes) -> ValidationResult:
    """验证文件大小"""
    size = len(content)

    if size == 0:
        return ValidationResult(
            is_valid=False,
            error=ValidationError(
                code=ValidationErrorCode.FILE_EMPTY,
                message="文件为空",
                details={"size": 0}
            )
        )

    if size < MIN_FILE_SIZE:
        return ValidationResult(
            is_valid=False,
            error=ValidationError(
                code=ValidationErrorCode.FILE_TOO_SMALL,
                message=f"文件过小。最小要求 {format_size(MIN_FILE_SIZE)}",
                details={
                    "size": size,
                    "size_formatted": format_size(size),
                    "min_size": MIN_FILE_SIZE,
                    "min_size_formatted": format_size(MIN_FILE_SIZE)
                }
            )
        )

    if size > MAX_FILE_SIZE:
        return ValidationResult(
            is_valid=False,
            error=ValidationError(
                code=ValidationErrorCode.FILE_TOO_LARGE,
                message=f"文件过大。最大允许 {format_size(MAX_FILE_SIZE)}",
                details={
                    "size": size,
                    "size_formatted": format_size(size),
                    "max_size": MAX_FILE_SIZE,
                    "max_size_formatted": format_size(MAX_FILE_SIZE),
                    "exceeded_by": size - MAX_FILE_SIZE,
                    "exceeded_by_formatted": format_size(size - MAX_FILE_SIZE)
                }
            )
        )

    return ValidationResult(is_valid=True)


def validate_extension(filename: str) -> ValidationResult:
    """验证文件扩展名"""
    file_ext = Path(filename).suffix.lower()

    if file_ext not in ALLOWED_EXTENSIONS:
        return ValidationResult(
            is_valid=False,
            error=ValidationError(
                code=ValidationErrorCode.INVALID_EXTENSION,
                message=f"不支持的文件格式",
                details={
                    "extension": file_ext,
                    "allowed_extensions": list(ALLOWED_EXTENSIONS)
                }
            )
        )

    return ValidationResult(is_valid=True)


def validate_content_type(content: bytes) -> ValidationResult:
    """验证文件内容类型（Magic Bytes）"""
    for image_type, signatures in IMAGE_SIGNATURES.items():
        for signature in signatures:
            if content.startswith(signature):
                return ValidationResult(is_valid=True, detected_type=image_type)

    return ValidationResult(
        is_valid=False,
        error=ValidationError(
            code=ValidationErrorCode.INVALID_CONTENT,
            message="无效的图片文件。文件内容不是有效的图片格式",
            details={"hint": "请确保上传的是真实的JPG或PNG图片文件"}
        )
    )


def validate_extension_matches_content(file_ext: str, detected_type: str) -> ValidationResult:
    """验证扩展名与内容类型是否匹配"""
    expected_type = EXT_TYPE_MAP.get(file_ext.lower())

    if detected_type != expected_type:
        return ValidationResult(
            is_valid=False,
            error=ValidationError(
                code=ValidationErrorCode.EXTENSION_MISMATCH,
                message="文件扩展名与实际内容不匹配",
                details={
                    "extension": file_ext,
                    "expected_type": expected_type,
                    "actual_type": detected_type
                }
            )
        )

    return ValidationResult(is_valid=True)


def validate_image(filename: str, content: bytes) -> ValidationResult:
    """完整的图片验证流程"""
    # 1. 验证扩展名
    result = validate_extension(filename)
    if not result.is_valid:
        return result

    # 2. 验证文件大小
    result = validate_file_size(content)
    if not result.is_valid:
        return result

    # 3. 验证文件内容
    result = validate_content_type(content)
    if not result.is_valid:
        return result

    # 4. 验证扩展名与内容匹配
    file_ext = Path(filename).suffix.lower()
    result = validate_extension_matches_content(file_ext, result.detected_type)
    if not result.is_valid:
        return result

    return ValidationResult(is_valid=True, detected_type=result.detected_type)


# ============ API端点 ============
@app.post(
    "/upload/image",
    response_model=UploadSuccessResponse,
    responses={
        400: {"model": ValidationResponse, "description": "验证失败"}
    }
)
async def upload_image(file: UploadFile = File(...)):
    """
    上传图片文件

    - **支持格式**: JPG, PNG
    - **文件大小**: 1KB - 10MB
    - **验证**: 扩展名 + 文件内容 + 一致性检查
    """
    content = await file.read()

    # 执行验证
    validation = validate_image(file.filename, content)

    if not validation.is_valid:
        return ValidationResponse(error=validation.error).model_dump()

    # 生成唯一文件名并保存
    file_ext = Path(file.filename).suffix.lower()
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = UPLOAD_DIR / unique_filename

    with open(file_path, "wb") as f:
        f.write(content)

    return UploadSuccessResponse(
        data={
            "filename": unique_filename,
            "original_filename": file.filename,
            "size": len(content),
            "size_formatted": format_size(len(content)),
            "type": validation.detected_type,
            "path": str(file_path)
        }
    )


@app.get("/")
async def root():
    return {"message": "Personal Dietitian API", "docs": "/docs"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
