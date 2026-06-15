import io
import os
import pytest


class TestUploadFileExtension:
    """POST /api/uploads 扩展名校验"""

    def test_upload_txt_disguised_as_image_returns_400(self, client):
        """.txt 伪装图片 -> 400，扩展名在校验拒绝列表内"""
        file_bytes = b"fake content not really an image"
        files = {"file": ("fake.txt", io.BytesIO(file_bytes), "text/plain")}
        resp = client.post("/api/uploads", files=files)
        assert resp.status_code == 400
        detail = resp.json()["detail"]
        assert "不支持" in detail or "允许" in detail

    def test_upload_exe_disguised_returns_400(self, client):
        ".exe -> 400"
        file_bytes = b"MZ fake exe header"
        files = {"file": ("malware.exe", io.BytesIO(file_bytes),
                          "application/octet-stream")}
        resp = client.post("/api/uploads", files=files)
        assert resp.status_code == 400

    def test_upload_png_allowed_returns_200(self, client):
        ".png -> 200（文件内容不校验，仅扩展名）"
        fake_png = b"\x89PNG\r\n\x1a\nfake content"
        files = {"file": ("test.png", io.BytesIO(fake_png), "image/png")}
        resp = client.post("/api/uploads", files=files)
        assert resp.status_code == 200
        data = resp.json()
        assert data["path"].startswith("/uploads/")
        assert data["path"].endswith(".png")
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            data["path"].lstrip("/"),
        )
        if os.path.exists(filepath):
            os.unlink(filepath)

    def test_upload_jpg_case_insensitive_ext(self, client):
        "大写扩展名 .JPG -> 200（代码里 ext.lower()）"
        fake = b"\xff\xd8\xff fake jpg"
        files = {"file": ("TEST.JPG", io.BytesIO(fake), "image/jpeg")}
        resp = client.post("/api/uploads", files=files)
        assert resp.status_code == 200
        filepath = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            resp.json()["path"].lstrip("/"),
        )
        if os.path.exists(filepath):
            os.unlink(filepath)

    def test_upload_no_extension_returns_400(self, client):
        """边界：无扩展名文件 -> 400"""
        fake = b"no extension"
        files = {"file": ("README", io.BytesIO(fake), "text/plain")}
        resp = client.post("/api/uploads", files=files)
        assert resp.status_code == 400
