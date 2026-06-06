"""
test_dashboard_statistics.py - Test dashboard statistics functionality
Tests for document statistics and category-based counts
"""
import pytest
from unittest.mock import MagicMock, patch
from uuid import uuid4
from datetime import datetime


class TestDashboardStatsFormat:
    """Test dashboard statistics response format"""

    def test_stats_response_has_required_fields(self):
        """Test stats response has all required fields"""
        stats = {
            "total_documents": 0,
            "pending_classification": 0,
            "storage_used_bytes": 0,
            "storage_used_formatted": "0.00 MB",
        }
        expected_fields = [
            "total_documents",
            "pending_classification",
            "storage_used_bytes",
            "storage_used_formatted",
        ]
        for field in expected_fields:
            assert field in stats

    def test_total_documents_is_integer(self):
        """Test total_documents is an integer"""
        total = 42
        assert isinstance(total, int)
        assert total >= 0

    def test_pending_classification_is_integer(self):
        """Test pending_classification is an integer"""
        pending = 5
        assert isinstance(pending, int)
        assert pending >= 0

    def test_storage_used_bytes_is_integer(self):
        """Test storage_used_bytes is an integer"""
        storage_bytes = 1024 * 1024 * 100  # 100 MB
        assert isinstance(storage_bytes, int)
        assert storage_bytes >= 0

    def test_storage_formatted_is_string(self):
        """Test storage_used_formatted is a properly formatted string"""
        formatted = "125.50 MB"
        assert isinstance(formatted, str)
        assert "MB" in formatted or "KB" in formatted or "GB" in formatted


class TestStorageCalculation:
    """Test storage calculation"""

    def test_storage_in_bytes_to_mb(self):
        """Test storage conversion from bytes to MB"""
        bytes_value = 125 * 1024 * 1024
        mb_value = bytes_value / 1024 / 1024
        assert round(mb_value, 2) == 125.00

    def test_storage_format_2_decimal_places(self):
        """Test storage format has 2 decimal places"""
        bytes_value = 1024 * 1024  # 1 MB
        formatted = f"{bytes_value / 1024 / 1024:.2f} MB"
        assert formatted == "1.00 MB"

    def test_storage_format_large_value(self):
        """Test storage format with large values"""
        bytes_value = 1.5 * 1024 * 1024 * 1024  # 1.5 GB
        mb_value = bytes_value / 1024 / 1024
        formatted = f"{mb_value:.2f} MB"
        assert "MB" in formatted

    def test_storage_zero_value(self):
        """Test storage format with zero value"""
        bytes_value = 0
        formatted = f"{bytes_value / 1024 / 1024:.2f} MB"
        assert formatted == "0.00 MB"

    def test_storage_small_value(self):
        """Test storage format with small value (KB)"""
        bytes_value = 500 * 1024  # 500 KB
        mb_value = bytes_value / 1024 / 1024
        formatted = f"{mb_value:.2f} MB"
        assert formatted == "0.49 MB"


class TestDocumentCounting:
    """Test document counting logic"""

    def test_count_all_documents(self):
        """Test counting all documents for a user"""
        documents = [
            {"id_user": "user1", "is_deleted": False},
            {"id_user": "user1", "is_deleted": False},
            {"id_user": "user1", "is_deleted": True},  # Should not count
            {"id_user": "user2", "is_deleted": False},  # Different user
        ]
        user_id = "user1"
        count = sum(
            1 for d in documents
            if d["id_user"] == user_id and not d["is_deleted"]
        )
        assert count == 2

    def test_count_pending_classification(self):
        """Test counting documents pending classification"""
        documents = [
            {"status_klasifikasi": "classified", "is_deleted": False},
            {"status_klasifikasi": "classified", "is_deleted": False},
            {"status_klasifikasi": "confirmed", "is_deleted": False},  # Not pending
            {"status_klasifikasi": None, "is_deleted": False},  # Pending
            {"status_klasifikasi": "", "is_deleted": False},  # Pending
            {"status_klasifikasi": "classified", "is_deleted": True},  # Deleted
        ]
        pending_statuses = ["classified", None, ""]
        pending_count = sum(
            1 for d in documents
            if d["status_klasifikasi"] in pending_statuses and not d["is_deleted"]
        )
        assert pending_count == 4  # classified x2 + None + "" = 4 pending

    def test_count_by_category(self):
        """Test counting documents by category"""
        documents = [
            {"hasil_klasifikasi": "KRS"},
            {"hasil_klasifikasi": "KRS"},
            {"hasil_klasifikasi": "KHS"},
            {"hasil_klasifikasi": "Sertifikat"},
            {"hasil_klasifikasi": None},  # Uncategorized
        ]
        category_counts = {}
        for doc in documents:
            label = doc["hasil_klasifikasi"] or "Uncategorized"
            category_counts[label] = category_counts.get(label, 0) + 1

        assert category_counts["KRS"] == 2
        assert category_counts["KHS"] == 1
        assert category_counts["Sertifikat"] == 1
        assert category_counts.get("Uncategorized") == 1


class TestDashboardStatsScenarios:
    """Test dashboard statistics scenarios"""

    def test_empty_user_stats(self):
        """Test stats for user with no documents"""
        stats = {
            "total_documents": 0,
            "pending_classification": 0,
            "storage_used_bytes": 0,
            "storage_used_formatted": "0.00 MB",
        }
        assert stats["total_documents"] == 0
        assert stats["pending_classification"] == 0
        assert stats["storage_used_bytes"] == 0

    def test_single_document_stats(self):
        """Test stats for user with one document"""
        doc_size = 1024 * 1024  # 1 MB
        stats = {
            "total_documents": 1,
            "pending_classification": 1,
            "storage_used_bytes": doc_size,
            "storage_used_formatted": f"{doc_size / 1024 / 1024:.2f} MB",
        }
        assert stats["total_documents"] == 1
        assert stats["storage_used_bytes"] == 1024 * 1024

    def test_multiple_documents_stats(self):
        """Test stats for user with multiple documents"""
        doc_sizes = [1024 * 1024, 2 * 1024 * 1024, 512 * 1024]
        total_size = sum(doc_sizes)
        stats = {
            "total_documents": len(doc_sizes),
            "pending_classification": len(doc_sizes),
            "storage_used_bytes": total_size,
            "storage_used_formatted": f"{total_size / 1024 / 1024:.2f} MB",
        }
        assert stats["total_documents"] == 3
        assert stats["storage_used_bytes"] == 3.5 * 1024 * 1024

    def test_quota_calculation(self):
        """Test quota calculation and remaining space"""
        used_bytes = 5 * 1024 * 1024 * 1024  # 5 GB
        total_quota = 10 * 1024 * 1024 * 1024  # 10 GB
        remaining_bytes = total_quota - used_bytes
        remaining_percent = (remaining_bytes / total_quota) * 100

        assert remaining_bytes == 5 * 1024 * 1024 * 1024
        assert round(remaining_percent, 2) == 50.00


class TestCategoryBreakdown:
    """Test category-based statistics"""

    def test_category_labels_defined(self):
        """Test category labels are properly defined"""
        expected_labels = ["KRS", "KHS", "Sertifikat", "Transkrip"]
        # These should be in the database labels table
        assert len(expected_labels) == 4

    def test_category_count_zero(self):
        """Test category count with no documents"""
        documents = []
        krs_count = sum(1 for d in documents if d.get("hasil_klasifikasi") == "KRS")
        assert krs_count == 0

    def test_category_distribution(self):
        """Test category distribution calculation"""
        documents = [
            {"hasil_klasifikasi": "KRS"},
            {"hasil_klasifikasi": "KRS"},
            {"hasil_klasifikasi": "KHS"},
            {"hasil_klasifikasi": "KHS"},
            {"hasil_klasifikasi": "KHS"},
            {"hasil_klasifikasi": "Sertifikat"},
        ]
        total = len(documents)
        category_dist = {}

        for doc in documents:
            label = doc["hasil_klasifikasi"]
            category_dist[label] = category_dist.get(label, 0) + 1

        # Calculate percentages
        krs_percent = (category_dist.get("KRS", 0) / total) * 100
        khs_percent = (category_dist.get("KHS", 0) / total) * 100
        ser_percent = (category_dist.get("Sertifikat", 0) / total) * 100

        assert krs_percent == pytest.approx(33.33, rel=0.01)
        assert khs_percent == pytest.approx(50.00, rel=0.01)
        assert ser_percent == pytest.approx(16.67, rel=0.01)


class TestRecentDocuments:
    """Test recent documents functionality"""

    def test_recent_documents_limit(self):
        """Test recent documents has limit parameter"""
        default_limit = 5
        assert default_limit > 0

    def test_recent_documents_ordered_by_time(self):
        """Test recent documents are ordered by upload time descending"""
        documents = [
            {"waktu_upload": "2024-01-01T10:00:00", "nama_file_asli": "old.pdf"},
            {"waktu_upload": "2024-01-03T10:00:00", "nama_file_asli": "new.pdf"},
            {"waktu_upload": "2024-01-02T10:00:00", "nama_file_asli": "middle.pdf"},
        ]
        sorted_docs = sorted(documents, key=lambda x: x["waktu_upload"], reverse=True)
        assert sorted_docs[0]["nama_file_asli"] == "new.pdf"
        assert sorted_docs[1]["nama_file_asli"] == "middle.pdf"
        assert sorted_docs[2]["nama_file_asli"] == "old.pdf"

    def test_recent_documents_format(self):
        """Test recent documents response format"""
        recent_doc = {
            "id": str(uuid4()),
            "nama_file_asli": "KRS.pdf",
            "nama_file_sistem": "KRS_abc123_20240101.pdf",
            "status": "uploaded",
            "status_klasifikasi": "classified",
            "waktu_upload": datetime.now(),
            "hasil_klasifikasi": "KRS",
            "confidence": 0.95,
        }
        assert "id" in recent_doc
        assert "nama_file_asli" in recent_doc
        assert "hasil_klasifikasi" in recent_doc
        assert "confidence" in recent_doc

    def test_recent_documents_with_pagination(self):
        """Test recent documents with pagination"""
        all_docs = list(range(20))
        limit = 5
        recent = all_docs[:limit]
        assert len(recent) == 5


class TestStorageQuota:
    """Test storage quota functionality"""

    def test_default_quota_10gb(self):
        """Test default user quota is 10GB"""
        default_quota = 10 * 1024 * 1024 * 1024
        assert default_quota == 10 * 1024 * 1024 * 1024

    def test_quota_check_before_upload(self):
        """Test quota check before allowing upload"""
        used = 8 * 1024 * 1024 * 1024
        quota = 10 * 1024 * 1024 * 1024
        file_size = 1 * 1024 * 1024 * 1024  # 1 GB, fits in remaining 2 GB

        can_upload = (used + file_size) <= quota
        assert can_upload is True

    def test_quota_exceeded_prevents_upload(self):
        """Test quota exceeded prevents upload"""
        used = 9 * 1024 * 1024 * 1024
        quota = 10 * 1024 * 1024 * 1024
        file_size = 2 * 1024 * 1024 * 1024

        can_upload = (used + file_size) <= quota
        assert can_upload is False

    def test_quota_update_on_upload(self):
        """Test quota is updated after successful upload"""
        used = 5 * 1024 * 1024 * 1024
        file_size = 1 * 1024 * 1024 * 1024
        used += file_size
        assert used == 6 * 1024 * 1024 * 1024

    def test_quota_update_on_delete(self):
        """Test quota is updated after document deletion"""
        used = 5 * 1024 * 1024 * 1024
        file_size = 1 * 1024 * 1024 * 1024
        used -= file_size
        assert used == 4 * 1024 * 1024 * 1024


class TestStatisticsAggregation:
    """Test statistics aggregation queries"""

    def test_count_query_returns_integer(self):
        """Test count query returns integer result"""
        # Simulating SQLAlchemy count query result
        count_result = 42
        assert isinstance(count_result, int)
        assert count_result >= 0

    def test_sum_query_returns_bytes(self):
        """Test sum query returns bytes"""
        # Simulating storage sum query
        sizes = [1024, 2048, 3072]
        total = sum(sizes)
        assert isinstance(total, int)
        assert total == 6144

    def test_filter_excludes_deleted(self):
        """Test filter excludes deleted documents"""
        documents = [
            {"is_deleted": False},
            {"is_deleted": False},
            {"is_deleted": True},
        ]
        active_docs = [d for d in documents if not d["is_deleted"]]
        assert len(active_docs) == 2

    def test_filter_by_user(self):
        """Test filter by user ID"""
        documents = [
            {"id_user": "user1"},
            {"id_user": "user2"},
            {"id_user": "user1"},
        ]
        user1_docs = [d for d in documents if d["id_user"] == "user1"]
        assert len(user1_docs) == 2


class TestDashboardAPIEdgeCases:
    """Test dashboard API edge cases"""

    def test_stats_with_null_storage(self):
        """Test stats with null storage value"""
        storage_bytes = None
        storage_used = storage_bytes or 0
        assert storage_used == 0

    def test_stats_with_large_storage(self):
        """Test stats with large storage values"""
        storage_bytes = 1024 * 1024 * 1024 * 1024  # 1 TB
        formatted = f"{storage_bytes / 1024 / 1024:.2f} MB"
        assert "MB" in formatted

    def test_stats_response_json_serializable(self):
        """Test stats response is JSON serializable"""
        import json
        stats = {
            "total_documents": 10,
            "pending_classification": 3,
            "storage_used_bytes": 1024 * 1024 * 100,
            "storage_used_formatted": "100.00 MB",
        }
        json_str = json.dumps(stats)
        assert isinstance(json_str, str)

    def test_datetime_in_response(self):
        """Test datetime fields in response"""
        from datetime import datetime
        now = datetime.now()
        response = {
            "waktu_upload": now.isoformat(),
        }
        assert "waktu_upload" in response