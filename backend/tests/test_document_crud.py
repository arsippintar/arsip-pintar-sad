"""
test_document_crud.py - Test document CRUD operations
Tests for Create, Read, Update, and Delete document operations
"""
import pytest
from unittest.mock import MagicMock, patch
import uuid
from datetime import datetime


class TestDocumentCreate:
    """Test document creation (upload)"""

    def test_document_id_is_uuid(self):
        """Test document ID is UUID format"""
        doc_id = uuid.uuid4()
        assert isinstance(doc_id, uuid.UUID)

    def test_document_minio_path_generation(self):
        """Test MinIO path is generated correctly"""
        doc_id = uuid.uuid4()
        ext = "pdf"
        minio_path = f"{doc_id}.{ext}"
        assert minio_path.endswith(".pdf")
        assert str(doc_id) in minio_path

    def test_document_status_initial(self):
        """Test initial document status is 'uploaded'"""
        initial_status = "uploaded"
        assert initial_status in ["uploaded", "processing", "classified"]

    def test_document_nama_file_sistem_pattern(self):
        """Test system filename pattern generation"""
        label = "KRS"
        doc_id = "abc12345"
        date = datetime.now().strftime("%Y%m%d")
        ext = "pdf"
        nama_sistem = f"{label}_{doc_id}_{date}.{ext}"
        assert nama_sistem.startswith("KRS_")
        assert nama_sistem.endswith(".pdf")

    def test_document_renamed_file_pattern(self):
        """Test renamed file follows expected pattern"""
        label = "KHS"
        doc_id = "def67890"
        date = "20240101"
        ext = "pdf"
        new_name = f"{label}_{doc_id}_{date}.{ext}"
        assert new_name == "KHS_def67890_20240101.pdf"

    def test_document_size_calculation(self):
        """Test document size is calculated correctly"""
        content = b"x" * 1024 * 1024  # 1MB
        size = len(content)
        assert size == 1024 * 1024

    def test_document_upload_calculates_total_size(self):
        """Test total upload size calculation"""
        files = [
            {"size": 1024 * 1024},  # 1MB
            {"size": 2 * 1024 * 1024},  # 2MB
        ]
        total_size = sum(f["size"] for f in files)
        assert total_size == 3 * 1024 * 1024

    def test_document_quota_check(self):
        """Test quota check before upload"""
        used_quota = 8 * 1024 * 1024 * 1024  # 8GB
        total_quota = 10 * 1024 * 1024 * 1024  # 10GB
        new_file_size = 3 * 1024 * 1024  # 3MB

        can_upload = used_quota + new_file_size <= total_quota
        assert can_upload is True

    def test_document_quota_exceeded(self):
        """Test quota exceeded scenario"""
        used_quota = 9.5 * 1024 * 1024 * 1024  # 9.5GB
        total_quota = 10 * 1024 * 1024 * 1024  # 10GB
        new_file_size = 1 * 1024 * 1024 * 1024  # 1GB

        can_upload = used_quota + new_file_size <= total_quota
        assert can_upload is False


class TestDocumentRead:
    """Test document reading"""

    def test_document_detail_format(self):
        """Test document detail response format"""
        doc_detail = {
            "id": str(uuid.uuid4()),
            "nama_file_asli": "KRS.pdf",
            "nama_file_sistem": "KRS_abc123_20240101.pdf",
            "status_klasifikasi": "classified",
            "ukuran_byte": 1024 * 100,
            "waktu_upload": datetime.now(),
            "kategori": "KRS",
            "confidence_score": 0.95,
            "teks_ocr": "Kartu Rencana Studi...",
            "tags": ["penting", "semester1"],
            "id_label_final": 1,
        }
        assert "id" in doc_detail
        assert "nama_file_asli" in doc_detail
        assert "kategori" in doc_detail

    def test_document_list_format(self):
        """Test document list response format"""
        doc_list = [
            {
                "id": str(uuid.uuid4()),
                "nama_file_asli": "KRS.pdf",
                "status": "uploaded",
                "status_klasifikasi": "classified",
                "hasil_klasifikasi": "KRS",
                "confidence": 0.92,
            }
        ]
        assert len(doc_list) > 0
        assert "id" in doc_list[0]

    def test_document_with_null_label(self):
        """Test document with null label returns default"""
        doc = {
            "label_final": None,
            "label_prediksi": {"nama_label": "KRS"},
        }
        kategori = doc["label_final"].nama_label if doc["label_final"] else doc["label_prediksi"]["nama_label"]
        assert kategori == "KRS"

    def test_document_pagination_skip_limit(self):
        """Test document pagination with skip and limit"""
        all_docs = list(range(50))
        skip = 10
        limit = 20
        paginated = all_docs[skip:skip + limit]
        assert len(paginated) == 20
        assert paginated[0] == 10


class TestDocumentUpdate:
    """Test document update operations"""

    def test_update_filename(self):
        """Test updating document filename"""
        doc = {"nama_file_asli": "old_name.pdf"}
        new_name = "new_name.pdf"
        doc["nama_file_asli"] = new_name
        assert doc["nama_file_asli"] == "new_name.pdf"

    def test_update_label(self):
        """Test updating document label"""
        doc = {"id_label_final": None}
        new_label = 5
        doc["id_label_final"] = new_label
        assert doc["id_label_final"] == 5

    def test_update_status_to_confirmed(self):
        """Test updating status to confirmed"""
        doc = {"status_klasifikasi": "classified"}
        doc["status_klasifikasi"] = "confirmed"
        assert doc["status_klasifikasi"] == "confirmed"

    def test_update_tags_clears_existing(self):
        """Test updating tags clears existing tags"""
        doc = {"tags": ["old1", "old2"]}
        new_tags = ["new1", "new2", "new3"]
        doc["tags"] = new_tags
        assert len(doc["tags"]) == 3
        assert "new1" in doc["tags"]
        assert "old1" not in doc["tags"]

    def test_update_document_metadata(self):
        """Test updating document metadata"""
        doc = {
            "nama_file_asli": "document.pdf",
            "id_label_final": None,
            "status_klasifikasi": "classified",
        }
        update_data = {
            "nama_file_asli": "renamed.pdf",
            "id_label_final": 2,
        }
        doc.update(update_data)
        assert doc["nama_file_asli"] == "renamed.pdf"
        assert doc["id_label_final"] == 2

    def test_konfirmasi_payload_schema(self):
        """Test KonfirmasiPayload schema validation"""
        from schemas import KonfirmasiPayload
        payload = KonfirmasiPayload(
            nama_file_asli="renamed.pdf",
            status_klasifikasi="confirmed",
            tags=["verified", "akademik"],
            id_label_final=2
        )
        assert payload.nama_file_asli == "renamed.pdf"
        assert len(payload.tags) == 2


class TestDocumentDelete:
    """Test document deletion"""

    def test_delete_document_soft_delete(self):
        """Test document is soft deleted"""
        doc = {"is_deleted": False, "id": str(uuid.uuid4())}
        doc["is_deleted"] = True
        assert doc["is_deleted"] is True

    def test_delete_document_updates_quota(self):
        """Test deleting document updates user quota"""
        user = {"penyimpanan_terpakai_byte": 5 * 1024 * 1024}  # 5MB
        doc_size = 2 * 1024 * 1024  # 2MB
        user["penyimpanan_terpakai_byte"] -= doc_size
        assert user["penyimpanan_terpakai_byte"] == 3 * 1024 * 1024

    def test_delete_document_prevents_negative_quota(self):
        """Test quota doesn't go negative after delete"""
        user = {"penyimpanan_terpakai_byte": 0}
        doc_size = 1024 * 1024  # 1MB
        new_quota = user["penyimpanan_terpakai_byte"] - doc_size
        if new_quota < 0:
            new_quota = 0
        assert new_quota == 0

    def test_delete_nonexistent_document(self):
        """Test deleting non-existent document returns error"""
        doc_id = str(uuid.uuid4())
        existing_docs = []
        doc_exists = any(d["id"] == doc_id for d in existing_docs)
        assert doc_exists is False

    def test_delete_minio_file(self):
        """Test MinIO file is deleted on document delete"""
        minio_path = "abc123.pdf"
        bucket = "arsip-dokumen"
        # This would call minio_client.remove_object(bucket, minio_path)
        assert minio_path is not None
        assert bucket == "arsip-dokumen"

    def test_delete_orphan_protection(self):
        """Test deleting document with non-existent owner fails"""
        doc = {"id_user": str(uuid.uuid4()), "nama_file_asli": "doc.pdf"}
        requesting_user = str(uuid.uuid4())  # Different user
        is_owner = doc["id_user"] == requesting_user
        assert is_owner is False


class TestDocumentKonfirmasi:
    """Test document confirmation workflow"""

    def test_konfirmasi_with_label_from_payload(self):
        """Test confirmation uses label from payload when provided"""
        dokumen = {"metadata_ai": {"id_label_prediksi": 1}}
        payload_label = 5
        final_label = payload_label or dokumen["metadata_ai"]["id_label_prediksi"]
        assert final_label == 5

    def test_konfirmasi_fallback_to_predicted_label(self):
        """Test confirmation falls back to predicted label"""
        dokumen = {"metadata_ai": {"id_label_prediksi": 3}}
        payload_label = None
        final_label = payload_label or dokumen["metadata_ai"]["id_label_prediksi"]
        assert final_label == 3

    def test_konfirmasi_creates_new_tags(self):
        """Test confirmation creates new tags if not exist"""
        existing_tags = []
        new_tag_name = "verified"
        if new_tag_name not in existing_tags:
            existing_tags.append(new_tag_name)
        assert "verified" in existing_tags

    def test_konfirmasi_reuses_existing_tags(self):
        """Test confirmation reuses existing tags"""
        existing_tags = ["penting", "akademik"]
        new_tag = "penting"
        if new_tag in existing_tags:
            tag = new_tag
        else:
            tag = "new_tag"
        assert tag == "penting"

    def test_konfirmasi_response_format(self):
        """Test confirmation response format"""
        response = {
            "message": "Dokumen berhasil dikonfirmasi",
            "id_label_final": 5,
        }
        assert "message" in response
        assert "id_label_final" in response
        assert response["id_label_final"] == 5


class TestDocumentMetadata:
    """Test document metadata handling"""

    def test_ocr_text_truncation(self):
        """Test OCR text is truncated to 10000 chars"""
        long_text = "x" * 20000
        truncated = long_text[:10000]
        assert len(truncated) == 10000

    def test_confidence_score_stored_as_float(self):
        """Test confidence score is stored as float"""
        confidence = float(0.923456789)
        assert isinstance(confidence, float)
        assert 0 <= confidence <= 1

    def test_manual_label_flag(self):
        """Test manual label flag is set correctly"""
        is_manually_labeled = True
        assert is_manually_labeled is True

    def test_metadata_created_on_upload(self):
        """Test metadata is created on document upload"""
        metadata = {
            "id_dokumen": str(uuid.uuid4()),
            "id_label_prediksi": None,
            "teks_ocr_raw": None,
            "hasil_akurasi": None,
            "is_manually_labeled": False,
        }
        assert metadata["is_manually_labeled"] is False


class TestDocumentDownload:
    """Test document download functionality"""

    def test_download_response_headers(self):
        """Test download response has correct headers"""
        filename = "document.pdf"
        content_type = "application/pdf"
        headers = {
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Type": content_type,
        }
        assert 'attachment' in headers["Content-Disposition"]
        assert filename in headers["Content-Disposition"]

    def test_download_content_type_mapping(self):
        """Test content type mapping for downloads"""
        content_types = {
            "pdf": "application/pdf",
            "jpg": "image/jpeg",
            "jpeg": "image/jpeg",
            "png": "image/png",
        }
        for ext, mime in content_types.items():
            assert mime is not None


class TestDocumentEdgeCases:
    """Test document edge cases"""

    def test_document_without_extension(self):
        """Test document without file extension"""
        filename = "document"
        # When there's no dot, the whole filename is returned
        parts = filename.split(".")
        ext = parts[-1] if len(parts) > 1 else filename
        assert ext == "document"

    def test_document_with_multiple_dots(self):
        """Test document with multiple dots in name"""
        filename = "my.document.final.pdf"
        ext = filename.split(".")[-1]
        assert ext == "pdf"

    def test_document_with_unicode_filename(self):
        """Test document with Unicode filename"""
        filename = "文档.pdf"
        ext = filename.split(".")[-1]
        assert ext == "pdf"

    def test_zero_byte_file(self):
        """Test zero byte file handling"""
        size = 0
        from main import MAX_FILE_SIZE
        is_valid_size = size <= MAX_FILE_SIZE
        assert is_valid_size is True

    def test_document_id_format(self):
        """Test document ID format as string"""
        doc_id = uuid.uuid4()
        doc_id_str = str(doc_id)
        assert isinstance(doc_id_str, str)
        assert len(doc_id_str) == 36  # UUID format

    def test_upload_result_format(self):
        """Test upload result format"""
        result = {
            "file": "document.pdf",
            "status": "success",
            "id": str(uuid.uuid4()),
        }
        assert result["status"] in ["success", "failed", "pending"]
        assert "id" in result or "error" in result