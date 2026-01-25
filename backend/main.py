import uuid
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Personal Dietitian API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Image upload directory
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Config constants
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
MIN_FILE_SIZE = 1024  # 1KB minimum file size

# File type magic-byte signatures (Magic Bytes)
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


# ============ Response models ============
class ValidationErrorCode(str, Enum):
    """Validation error codes"""
    FILE_EMPTY = "FILE_EMPTY"
    FILE_TOO_SMALL = "FILE_TOO_SMALL"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    INVALID_EXTENSION = "INVALID_EXTENSION"
    INVALID_CONTENT = "INVALID_CONTENT"
    EXTENSION_MISMATCH = "EXTENSION_MISMATCH"


class ValidationError(BaseModel):
    """Validation error details"""
    code: ValidationErrorCode
    message: str
    field: str = "file"
    details: dict | None = None


class ValidationResponse(BaseModel):
    """Validation failure response"""
    success: bool = False
    error: ValidationError


class UploadSuccessResponse(BaseModel):
    """Upload success response"""
    success: bool = True
    message: str = "Image uploaded successfully"
    data: dict


# ============ Validation result ============
@dataclass
class ValidationResult:
    """Validation result"""
    is_valid: bool
    error: ValidationError | None = None
    detected_type: str | None = None


def format_size(size_bytes: int) -> str:
    """Format file size as human-readable string"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.2f} MB"


# ============ Validation functions ============
def validate_file_size(content: bytes) -> ValidationResult:
    """Validate file size"""
    size = len(content)

    if size == 0:
        return ValidationResult(
            is_valid=False,
            error=ValidationError(
                code=ValidationErrorCode.FILE_EMPTY,
                message="File is empty",
                details={"size": 0}
            )
        )

    if size < MIN_FILE_SIZE:
        return ValidationResult(
            is_valid=False,
            error=ValidationError(
                code=ValidationErrorCode.FILE_TOO_SMALL,
                message=f"File too small. Minimum required {format_size(MIN_FILE_SIZE)}",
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
                message=f"File too large. Maximum allowed {format_size(MAX_FILE_SIZE)}",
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
    """Validate file extension"""
    file_ext = Path(filename).suffix.lower()

    if file_ext not in ALLOWED_EXTENSIONS:
        return ValidationResult(
            is_valid=False,
            error=ValidationError(
                code=ValidationErrorCode.INVALID_EXTENSION,
                message="Unsupported file format",
                details={
                    "extension": file_ext,
                    "allowed_extensions": list(ALLOWED_EXTENSIONS)
                }
            )
        )

    return ValidationResult(is_valid=True)


def validate_content_type(content: bytes) -> ValidationResult:
    """Validate file content type (Magic Bytes)"""
    for image_type, signatures in IMAGE_SIGNATURES.items():
        for signature in signatures:
            if content.startswith(signature):
                return ValidationResult(is_valid=True, detected_type=image_type)

    return ValidationResult(
        is_valid=False,
        error=ValidationError(
            code=ValidationErrorCode.INVALID_CONTENT,
            message="Invalid image file. File content is not a valid image format",
            details={"hint": "Please ensure you are uploading a real JPG or PNG image file"}
        )
    )


def validate_extension_matches_content(file_ext: str, detected_type: str) -> ValidationResult:
    """Validate that extension matches content type"""
    expected_type = EXT_TYPE_MAP.get(file_ext.lower())

    if detected_type != expected_type:
        return ValidationResult(
            is_valid=False,
            error=ValidationError(
                code=ValidationErrorCode.EXTENSION_MISMATCH,
                message="File extension does not match actual content",
                details={
                    "extension": file_ext,
                    "expected_type": expected_type,
                    "actual_type": detected_type
                }
            )
        )

    return ValidationResult(is_valid=True)


def validate_image(filename: str, content: bytes) -> ValidationResult:
    """Full image validation pipeline"""
    # 1. Validate extension
    result = validate_extension(filename)
    if not result.is_valid:
        return result

    # 2. Validate file size
    result = validate_file_size(content)
    if not result.is_valid:
        return result

    # 3. Validate file content
    result = validate_content_type(content)
    if not result.is_valid:
        return result

    # 4. Validate extension matches content
    file_ext = Path(filename).suffix.lower()
    result = validate_extension_matches_content(file_ext, result.detected_type)
    if not result.is_valid:
        return result

    return ValidationResult(is_valid=True, detected_type=result.detected_type)


# ============ API endpoints ============
@app.post(
    "/upload/image",
    response_model=UploadSuccessResponse,
    responses={
        400: {"model": ValidationResponse, "description": "Validation failed"}
    }
)
async def upload_image(file: UploadFile = File(...)):
    """
    Upload image file

    - **Supported formats**: JPG, PNG
    - **File size**: 1KB - 10MB
    - **Validation**: extension + file content + consistency check
    """
    content = await file.read()

    # Run validation
    validation = validate_image(file.filename, content)

    if not validation.is_valid:
        return ValidationResponse(error=validation.error).model_dump()

    # Generate unique filename and save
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
