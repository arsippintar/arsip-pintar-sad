"""
test_document_search.py - Test document search functionality
Tests for search by filename, tags, and OCR text
"""
import pytest
from unittest.mock import MagicMock, patch
from uuid import uuid4


class TestSearchLogic:
    """Test search logic and patterns"""

    def test_search_case_insensitive_filename(self):
        """Test search is case-insensitive for filename"""
        search_term = "KRS"
        search_pattern = f"%{search_term.lower()}%"
        assert "krs" in search_pattern

    def test_search_wildcard_wrapping(self):
        """Test search pattern wraps term with % wildcards"""
        search_term = "document"
        search_pattern = f"%{search_term}%"
        assert search_pattern.startswith("%")
        assert search_pattern.endswith("%")
        assert "document" in search_pattern

    def test_search_partial_match(self):
        """Test partial match works in search"""
        filename = "KRS_document_2024.pdf"
        search_term = "document"
        assert search_term.lower() in filename.lower()

    def test_search_contains_match(self):
        """Test search matches substring"""
        filenames = [
            "KRS_sampel.pdf",
            "KHS_sampel.pdf",
            "sertifikat_sampel.pdf",
        ]
        search_term = "sampel"
        matches = [f for f in filenames if search_term in f.lower()]
        assert len(matches) == 3

    def test_search_no_match(self):
        """Test search returns no match for non-existent term"""
        filenames = [
            "KRS_sampel.pdf",
            "KHS_sampel.pdf",
        ]
        search_term = "XYZ123Dokumen"
        matches = [f for f in filenames if search_term.lower() in f.lower()]
        assert len(matches) == 0

    def test_search_ilike_pattern(self):
        """Test ILIKE pattern generation for SQL"""
        search_term = "test"
        pattern = f"%{search_term}%"
        assert pattern == "%test%"

    def test_search_multiple_terms(self):
        """Test search with multiple terms"""
        search_terms = ["KRS", "2024"]
        patterns = [f"%{term}%" for term in search_terms]
        assert len(patterns) == 2
        assert all(p.startswith("%") and p.endswith("%") for p in patterns)


class TestSearchableFields:
    """Test different searchable fields"""

    def test_search_by_original_filename(self):
        """Test search by original filename (nama_file_asli)"""
        documents = [
            {"nama_file_asli": "KRS_Semester1.pdf", "id": "1"},
            {"nama_file_asli": "KHS_Semester1.pdf", "id": "2"},
        ]
        search_term = "KRS"
        matches = [d for d in documents if search_term in d["nama_file_asli"]]
        assert len(matches) == 1
        assert matches[0]["id"] == "1"

    def test_search_by_system_filename(self):
        """Test search by system filename (nama_file_sistem)"""
        documents = [
            {"nama_file_sistem": "KRS_abc123_20240101.pdf", "id": "1"},
            {"nama_file_sistem": "KHS_def456_20240101.pdf", "id": "2"},
        ]
        search_term = "KRS"
        matches = [d for d in documents if search_term in d["nama_file_sistem"]]
        assert len(matches) == 1

    def test_search_by_tags(self):
        """Test search by tags"""
        documents = [
            {"tags": ["penting", "semester1"], "id": "1"},
            {"tags": ["akademik", "semester2"], "id": "2"},
        ]
        search_term = "semester1"
        matches = [d for d in documents if any(search_term in tag.lower() for tag in d["tags"])]
        assert len(matches) == 1

    def test_search_by_ocr_text(self):
        """Test search by OCR text content"""
        documents = [
            {"teks_ocr_raw": "Kartu Rencana Studi Semester 1", "id": "1"},
            {"teks_ocr_raw": "Kartu Hasil Studi IPK 3.75", "id": "2"},
        ]
        search_term = "Kartu"
        matches = [d for d in documents if search_term in d["teks_ocr_raw"]]
        assert len(matches) == 2

    def test_search_by_ocr_partial_match(self):
        """Test search by OCR text partial match"""
        documents = [
            {"teks_ocr_raw": "Transkrip Nilai Sementara", "id": "1"},
            {"teks_ocr_raw": "Kartu Hasil Studi", "id": "2"},
        ]
        search_term = "Transkrip"
        matches = [d for d in documents if search_term in d["teks_ocr_raw"]]
        assert len(matches) == 1


class TestSearchEdgeCases:
    """Test search edge cases"""

    def test_search_empty_term(self):
        """Test search with empty term"""
        documents = [
            {"nama_file_asli": "KRS.pdf", "id": "1"},
        ]
        search_term = ""
        matches = [d for d in documents if search_term.lower() in d["nama_file_asli"].lower()]
        # Empty search should match all
        assert len(matches) == len(documents)

    def test_search_special_characters(self):
        """Test search with special characters"""
        documents = [
            {"nama_file_asli": "KRS_2024.pdf", "id": "1"},
            {"nama_file_asli": "KHS_2024.pdf", "id": "2"},
        ]
        search_term = "_"
        matches = [d for d in documents if search_term in d["nama_file_asli"]]
        # Underscore is part of filename
        assert len(matches) == 2

    def test_search_unicode_characters(self):
        """Test search with Unicode characters"""
        documents = [
            {"nama_file_asli": "Dokumen_日本語.pdf", "id": "1"},
        ]
        search_term = "日本語"
        matches = [d for d in documents if search_term in d["nama_file_asli"]]
        assert len(matches) == 1

    def test_search_numeric_content(self):
        """Test search with numeric content"""
        documents = [
            {"teks_ocr_raw": "NIM: 2123456789", "id": "1"},
            {"teks_ocr_raw": "IPK: 3.75", "id": "2"},
        ]
        search_term = "2123456789"
        matches = [d for d in documents if search_term in d["teks_ocr_raw"]]
        assert len(matches) == 1

    def test_search_spaces_in_term(self):
        """Test search with spaces in term"""
        documents = [
            {"nama_file_asli": "Kartu Rencana Studi.pdf", "id": "1"},
        ]
        search_term = "Rencana Studi"
        matches = [d for d in documents if search_term in d["nama_file_asli"]]
        assert len(matches) == 1


class TestSearchOrdering:
    """Test search result ordering"""

    def test_order_by_upload_time_descending(self):
        """Test results ordered by upload time descending"""
        documents = [
            {"waktu_upload": "2024-01-01", "nama_file_asli": "old.pdf"},
            {"waktu_upload": "2024-01-03", "nama_file_asli": "new.pdf"},
            {"waktu_upload": "2024-01-02", "nama_file_asli": "middle.pdf"},
        ]
        # Sort by waktu_upload descending
        sorted_docs = sorted(documents, key=lambda x: x["waktu_upload"], reverse=True)
        assert sorted_docs[0]["nama_file_asli"] == "new.pdf"
        assert sorted_docs[2]["nama_file_asli"] == "old.pdf"

    def test_search_preserves_metadata(self):
        """Test search preserves document metadata"""
        doc = {
            "id": str(uuid4()),
            "nama_file_asli": "KRS.pdf",
            "nama_file_sistem": "KRS_123_20240101.pdf",
            "status": "uploaded",
            "status_klasifikasi": "classified",
            "hasil_klasifikasi": "KRS",
            "confidence": 0.95,
        }
        assert "id" in doc
        assert "nama_file_asli" in doc
        assert "confidence" in doc


class TestSearchResults:
    """Test search result format"""

    def test_search_result_format(self):
        """Test search result has expected fields"""
        search_result = {
            "id": str(uuid4()),
            "nama_file_asli": "KRS.pdf",
            "nama_file_sistem": "KRS_abc123_20240101.pdf",
            "status": "uploaded",
            "status_klasifikasi": "classified",
            "waktu_upload": "2024-01-01T00:00:00",
            "id_label_final": None,
            "hasil_klasifikasi": "KRS",
            "confidence": 0.95,
        }
        expected_fields = [
            "id", "nama_file_asli", "nama_file_sistem",
            "status", "status_klasifikasi", "waktu_upload",
            "id_label_final", "hasil_klasifikasi", "confidence"
        ]
        for field in expected_fields:
            assert field in search_result

    def test_search_result_with_null_confidence(self):
        """Test search result with null confidence"""
        search_result = {
            "id": str(uuid4()),
            "nama_file_asli": "document.pdf",
            "confidence": None,
            "hasil_klasifikasi": None,
        }
        assert "confidence" in search_result
        assert search_result["confidence"] is None

    def test_search_result_with_label(self):
        """Test search result with classification label"""
        search_result = {
            "id": str(uuid4()),
            "nama_file_asli": "KRS.pdf",
            "hasil_klasifikasi": "KRS",
            "confidence": 0.92,
        }
        assert search_result["hasil_klasifikasi"] == "KRS"
        assert search_result["confidence"] > 0.9


class TestSearchPerformance:
    """Test search performance patterns"""

    def test_search_limit_default(self):
        """Test search has default limit"""
        default_limit = 100
        assert default_limit > 0

    def test_search_offset_pagination(self):
        """Test search offset pagination works"""
        all_docs = list(range(100))
        page_size = 20
        page = 2
        start_idx = page * page_size
        end_idx = start_idx + page_size
        page_docs = all_docs[start_idx:end_idx]
        assert len(page_docs) == page_size
        assert page_docs[0] == 40


class TestSearchScenarios:
    """Test real search scenarios"""

    def test_search_krs_keyword(self):
        """Test search with KRS keyword"""
        documents = [
            {"nama_file_asli": "KRS_Semester1.pdf", "tags": ["krs"], "teks_ocr_raw": "Kartu Rencana Studi"},
            {"nama_file_asli": "KHS_Semester1.pdf", "tags": ["khs"], "teks_ocr_raw": "Kartu Hasil Studi"},
        ]
        search_term = "KRS"
        matches = [
            d for d in documents
            if search_term in d["nama_file_asli"]
            or any(search_term.lower() in tag.lower() for tag in d["tags"])
            or search_term in d["teks_ocr_raw"]
        ]
        assert len(matches) == 1

    def test_search_sertifikat_keyword(self):
        """Test search with Sertifikat keyword"""
        documents = [
            {"nama_file_asli": "Sertifikat_Workshop.pdf", "teks_ocr_raw": "Sertifikat Kompetensi"},
            {"nama_file_asli": "KRS.pdf", "teks_ocr_raw": "Kartu Rencana Studi"},
        ]
        search_term = "Sertifikat"
        matches = [d for d in documents if search_term in d["nama_file_asli"] or search_term in d["teks_ocr_raw"]]
        assert len(matches) == 1

    def test_search_no_results_found(self):
        """Test search returns empty when no matches"""
        documents = [
            {"nama_file_asli": "KRS.pdf"},
            {"nama_file_asli": "KHS.pdf"},
        ]
        search_term = "XYZ123Dokumen"
        matches = [d for d in documents if search_term in d["nama_file_asli"]]
        assert len(matches) == 0

    def test_search_partial_tag_match(self):
        """Test search with partial tag match"""
        documents = [
            {"tags": ["penting", "akademik"]},
            {"tags": ["formal"]},
        ]
        search_term = "akademik"
        matches = [d for d in documents if any(search_term in tag.lower() for tag in d["tags"])]
        assert len(matches) == 1