"""
图片上传API测试
"""
import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from main import app, UPLOAD_DIR, MAX_FILE_SIZE, MIN_FILE_SIZE

client = TestClient(app)


# ============ 测试数据 ============
# 有效的图片文件头 (Magic Bytes)
VALID_JPEG_HEADER = b"\xff\xd8\xff\xe0" + b"\x00" * 1024
VALID_PNG_HEADER = b"\x89PNG\r\n\x1a\n" + b"\x00" * 1024

# 无效的文件内容
INVALID_CONTENT = b"This is not an image file" + b"\x00" * 1024


class TestUploadImageSuccess:
    """测试上传成功的场景"""

    def test_upload_valid_jpeg(self):
        """测试上传有效的JPEG图片"""
        file_content = VALID_JPEG_HEADER
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(file_content), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["message"] == "图片上传成功"
        assert data["data"]["original_filename"] == "test.jpg"
        assert data["data"]["type"] == "jpeg"
        assert data["data"]["size"] == len(file_content)

    def test_upload_valid_png(self):
        """测试上传有效的PNG图片"""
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
        """测试使用.jpeg扩展名上传"""
        file_content = VALID_JPEG_HEADER
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpeg", io.BytesIO(file_content), "image/jpeg")}
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

    def test_uploaded_file_exists(self):
        """测试上传后文件确实存在"""
        file_content = VALID_JPEG_HEADER
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(file_content), "image/jpeg")}
        )

        data = response.json()
        file_path = Path(data["data"]["path"])
        assert file_path.exists()

        # 清理测试文件
        file_path.unlink()


class TestUploadImageExtensionValidation:
    """测试文件扩展名验证"""

    @pytest.mark.parametrize("extension", [".gif", ".webp", ".bmp", ".tiff", ".exe", ".txt"])
    def test_invalid_extension(self, extension):
        """测试不支持的文件扩展名"""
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
        """测试没有扩展名的文件"""
        response = client.post(
            "/upload/image",
            files={"file": ("testfile", io.BytesIO(VALID_JPEG_HEADER), "application/octet-stream")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "INVALID_EXTENSION"


class TestUploadImageSizeValidation:
    """测试文件大小验证"""

    def test_empty_file(self):
        """测试空文件"""
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(b""), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "FILE_EMPTY"

    def test_file_too_small(self):
        """测试文件过小"""
        # 创建小于 MIN_FILE_SIZE 的文件
        small_content = b"\xff\xd8\xff\xe0" + b"\x00" * 100  # 约104字节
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
        """测试文件过大"""
        # 创建大于 MAX_FILE_SIZE 的文件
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
        """测试文件刚好等于最大大小"""
        # 创建刚好等于 MAX_FILE_SIZE 的文件
        exact_content = VALID_JPEG_HEADER + b"\x00" * (MAX_FILE_SIZE - len(VALID_JPEG_HEADER))
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(exact_content), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 清理测试文件
        Path(data["data"]["path"]).unlink()

    def test_file_at_min_size(self):
        """测试文件刚好等于最小大小"""
        # 创建刚好等于 MIN_FILE_SIZE 的文件
        exact_content = VALID_JPEG_HEADER + b"\x00" * (MIN_FILE_SIZE - len(VALID_JPEG_HEADER))
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(exact_content), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

        # 清理测试文件
        Path(data["data"]["path"]).unlink()


class TestUploadImageContentValidation:
    """测试文件内容验证"""

    def test_invalid_content(self):
        """测试无效的文件内容"""
        response = client.post(
            "/upload/image",
            files={"file": ("test.jpg", io.BytesIO(INVALID_CONTENT), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "INVALID_CONTENT"

    def test_extension_content_mismatch_png_as_jpg(self):
        """测试PNG内容使用JPG扩展名"""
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
        """测试JPEG内容使用PNG扩展名"""
        response = client.post(
            "/upload/image",
            files={"file": ("test.png", io.BytesIO(VALID_JPEG_HEADER), "image/jpeg")}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert data["error"]["code"] == "EXTENSION_MISMATCH"


class TestUploadImageEdgeCases:
    """测试边界情况"""

    def test_uppercase_extension(self):
        """测试大写扩展名"""
        response = client.post(
            "/upload/image",
            files={"file": ("test.JPG", io.BytesIO(VALID_JPEG_HEADER), "image/jpeg")}
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

        # 清理测试文件
        Path(response.json()["data"]["path"]).unlink()

    def test_mixed_case_extension(self):
        """测试混合大小写扩展名"""
        response = client.post(
            "/upload/image",
            files={"file": ("test.JpG", io.BytesIO(VALID_JPEG_HEADER), "image/jpeg")}
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

        # 清理测试文件
        Path(response.json()["data"]["path"]).unlink()

    def test_filename_with_spaces(self):
        """测试文件名包含空格"""
        response = client.post(
            "/upload/image",
            files={"file": ("my test image.jpg", io.BytesIO(VALID_JPEG_HEADER), "image/jpeg")}
        )

        assert response.status_code == 200
        assert response.json()["success"] is True

        # 清理测试文件
        Path(response.json()["data"]["path"]).unlink()

    def test_unique_filenames(self):
        """测试生成的文件名是唯一的"""
        filenames = set()
        for _ in range(5):
            response = client.post(
                "/upload/image",
                files={"file": ("test.jpg", io.BytesIO(VALID_JPEG_HEADER), "image/jpeg")}
            )
            data = response.json()
            filenames.add(data["data"]["filename"])

            # 清理测试文件
            Path(data["data"]["path"]).unlink()

        assert len(filenames) == 5  # 所有文件名应该不同


class TestRootEndpoint:
    """测试根端点"""

    def test_root(self):
        """测试根路径"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "docs" in data


# ============ 清理 ============
@pytest.fixture(autouse=True)
def cleanup():
    """测试完成后清理上传目录中的测试文件"""
    yield
    # 清理所有测试生成的文件
    for file in UPLOAD_DIR.glob("*"):
        if file.is_file():
            file.unlink()
