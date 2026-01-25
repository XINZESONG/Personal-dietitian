"""
Image upload API tests
"""
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from main import app, UPLOAD_DIR, MAX_FILE_SIZE, MIN_FILE_SIZE

client = TestClient(app)


# ============ Test data ============
# Valid image file headers (Magic Bytes)
VALID_JPEG_HEADER = b"\xff\xd8\xff\xe0" + b"\x00" * 1024
VALID_PNG_HEADER = b"\x89PNG\r\n\x1a\n" + b"\x00" * 1024

# Invalid file content
INVALID_CONTENT = b"This is not an image file" + b"\x00" * 1024


class TestUploadImageSuccess:
    """Test successful upload scenarios"""

    def test_upload_valid_jpeg(self):
        """Test uploading a valid JPEG image"""
        file_content = VALID_JPEG_HEADER
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(file_content), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "Image uploaded successfully"
        assert data["data"]["original_filename"] == "test.jpg"
        assert data["data"]["type"] == "jpeg"
        assert data["data"]["size"] == len(file_content)

    def test_upload_valid_png(self):
        """Test uploading a valid PNG image"""
        file_content = VALID_PNG_HEADER
        response = client.post(
            "/upload/image",
            files={"file": ("test.png", io.BytesIO(file_content), "image/png")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["data"]["type"] == "png"

    def test_upload_jpeg_with_jpeg_extension(self):
        """Test upload with .jpeg extension"""
        file_content = VALID_JPEG_HEADER
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpeg", io.BytesIO(file_content), "image/jpeg")}
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_uploaded_file_exists(self):
        """Test that uploaded file exists on disk"""
        file_content = VALID_JPEG_HEADER
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(file_content), "image/jpeg")}
        )

        data = response.json()
        file_path = Path(data["data"]["path"])
        assert file_path.exists()

        # Clean up test file
        file_path.unlink()


class TestUploadImageExtensionValidation:
    """Test file extension validation"""

    @pytest.mark.parametrize("extension", [".gif", ".webp", ".bmp", ".tiff", ".exe", ".txt"])
    def test_invalid_extension(self, extension):
        """Test unsupported file extensions"""
        response = client.post(
            "/upload/image",
            files={"file": (f"test{extension}", io.BytesIO(VALID_JPEG_HEADER), "application/octet-stream")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "INVALID_EXTENSION"
        assert extension in str(data["error"]["details"]["extension"])

    def test_no_extension(self):
        """Test file with no extension"""
        response = client.post(
            "/upload/image",
            files={"file": ("testfile", io.BytesIO(VALID_JPEG_HEADER), "application/octet-stream")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "INVALID_EXTENSION"


class TestUploadImageSizeValidation:
    """Test file size validation"""

    def test_empty_file(self):
        """Test empty file"""
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(b""), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "FILE_EMPTY"

    def test_file_too_small(self):
        """Test file too small"""
        # Create file smaller than MIN_FILE_SIZE
        small_content = b"\xff\xd8\xff\xe0" + b"\x00" * 100  # ~104 bytes
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(small_content), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "FILE_TOO_SMALL"
        assert "min_size" in data["error"]["details"]

    def test_file_too_large(self):
        """Test file too large"""
        # Create file larger than MAX_FILE_SIZE
        large_content = VALID_JPEG_HEADER + b"\x00" * (MAX_FILE_SIZE + 1000)
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(large_content), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "FILE_TOO_LARGE"
        assert "exceeded_by" in data["error"]["details"]

    def test_file_at_max_size(self):
        """Test file exactly at maximum size"""
        # Create file exactly equal to MAX_FILE_SIZE
        exact_content = VALID_JPEG_HEADER + b"\x00" * (MAX_FILE_SIZE - len(VALID_JPEG_HEADER))
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(exact_content), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # Clean up test file
        Path(data["data"]["path"]).unlink()

    def test_file_at_min_size(self):
        """Test file exactly at minimum size"""
        # Create file exactly equal to MIN_FILE_SIZE
        exact_content = VALID_JPEG_HEADER + b"\x00" * (MIN_FILE_SIZE - len(VALID_JPEG_HEADER))
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(exact_content), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # Clean up test file
        Path(data["data"]["path"]).unlink()


class TestUploadImageContentValidation:
    """Test file content validation"""

    def test_invalid_content(self):
        """Test invalid file content"""
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(INVALID_CONTENT), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "INVALID_CONTENT"

    def test_extension_content_mismatch_png_as_jpg(self):
        """Test PNG content with JPG extension"""
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(VALID_PNG_HEADER), "image/png")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "EXTENSION_MISMATCH"
        assert data["error"]["details"]["expected_type"] == "jpeg"
        assert data["error"]["details"]["actual_type"] == "png"

    def test_extension_content_mismatch_jpg_as_png(self):
        """Test JPEG content with PNG extension"""
        response = client.post(
            "/upload/image",
            files={"file": ("test.png", io.BytesIO(VALID_JPEG_HEADER), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "EXTENSION_MISMATCH"


class TestUploadImageEdgeCases:
    """Test edge cases"""

    def test_uppercase_extension(self):
        """Test uppercase extension"""
        response = client.post(
            "/upload/image",
            files={"file": ("test.JPG", io.BytesIO(VALID_JPEG_HEADER), "image/jpeg")}
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

        # Clean up test file
        Path(response.json()["data"]["path"]).unlink()

    def test_mixed_case_extension(self):
        """Test mixed-case extension"""
        response = client.post(
            "/upload/image",
            files={"file": ("test.JpG", io.BytesIO(VALID_JPEG_HEADER), "image/jpeg")}
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

        # Clean up test file
        Path(response.json()["data"]["path"]).unlink()

    def test_filename_with_spaces(self):
        """Test filename with spaces"""
        response = client.post(
            "/upload/image",
            files={"file": ("my test image.jpg", io.BytesIO(VALID_JPEG_HEADER), "image/jpeg")}
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

        # Clean up test file
        Path(response.json()["data"]["path"]).unlink()

    def test_unique_filenames(self):
        """Test that generated filenames are unique"""
        filenames = set()
        for _ in range(5):
            response = client.post(
                "/upload/image",
                files={"file": ("test.jpg", io.BytesIO(VALID_JPEG_HEADER), "image/jpeg")}
            )
            data = response.json()
            filenames.add(data["data"]["filename"])

            # Clean up test file
            Path(data["data"]["path"]).unlink()

        assert len(filenames) == 5  # All filenames should differ


class TestRootEndpoint:
    """Test root endpoint"""

    def test_root(self):
        """Test root path"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "docs" in data


# ============ Cleanup ============
@pytest.fixture(autouse=True)
def cleanup():
    """Clean up test files in upload directory after each test"""
    yield
    # Remove all test-generated files
    for file in UPLOAD_DIR.glob("*"):
        if file.is_file():
            file.unlink()
