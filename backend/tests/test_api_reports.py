from datetime import datetime, timezone
from io import BytesIO
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.routers.reports import get_storage_backend
from app.services.storage_service import LocalDiskStorageBackend

client = TestClient(app)

VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00"
)


class InMemoryReportDb:
    """Minimal in-memory SQLAlchemy-like session for offline report unit tests."""

    def __init__(self):
        self.categories = {}
        self.statuses = {}
        self.reports = []
        self.history = []
        self.images = []

    def scalar(self, stmt):
        sql = str(stmt)
        if "FROM report_categories" in sql and "WHERE" in sql:
            for slug, cat in self.categories.items():
                if f"'{slug}'" in sql or hasattr(self, "_last_cat"):
                    pass
        if "count(" in sql.lower():
            return len(self.reports)
        return None

    def add(self, obj):
        now = datetime.now(timezone.utc)
        cls_name = obj.__class__.__name__
        if not getattr(obj, "id", None):
            obj.id = uuid4()
        if cls_name == "ReportCategory":
            obj.created_at = now
            self.categories[obj.slug] = obj
        elif cls_name == "ReportStatus":
            obj.created_at = now
            self.statuses[obj.slug] = obj
        elif cls_name == "CommunityReport":
            obj.created_at = now
            obj.updated_at = now
            obj.images = []
            obj.status_history = []
            self.reports.append(obj)
        elif cls_name == "ReportStatusHistory":
            obj.changed_at = now
            self.history.append(obj)
        elif cls_name == "ReportImage":
            obj.created_at = now
            self.images.append(obj)

    def flush(self):
        for r in self.reports:
            for c in self.categories.values():
                if c.id == r.category_id:
                    r.category = c
            for s in self.statuses.values():
                if s.id == r.status_id:
                    r.status = s

    def commit(self):
        self.flush()
        for img in self.images:
            for r in self.reports:
                if img.report_id == r.id and img not in r.images:
                    r.images.append(img)
        for h in self.history:
            for s in self.statuses.values():
                if s.id == h.new_status_id:
                    h.new_status = s
                if h.previous_status_id and s.id == h.previous_status_id:
                    h.previous_status = s
                elif h.previous_status_id is None:
                    h.previous_status = None
            for r in self.reports:
                if h.report_id == r.id and h not in r.status_history:
                    r.status_history.append(h)

    def refresh(self, _obj):
        self.commit()


def _seed_store(tmp_path):
    store = InMemoryReportDb()
    storage = LocalDiskStorageBackend(base_dir=tmp_path, max_size_bytes=1024)
    return store, storage


def test_submit_report_success_and_reporter_privacy(monkeypatch, tmp_path):
    store, storage = _seed_store(tmp_path)

    def _get_cat(db, slug):
        if slug not in db.categories:
            from app.models import ReportCategory
            from app.services.report_service import CATEGORY_LABELS, InvalidReportCategoryError
            if slug not in CATEGORY_LABELS:
                raise InvalidReportCategoryError(f"Unsupported: {slug}")
            name, desc = CATEGORY_LABELS[slug]
            cat = ReportCategory(slug=slug, name=name, description=desc)
            db.add(cat)
        return db.categories[slug]

    def _get_stat(db, slug):
        if slug not in db.statuses:
            from app.models import ReportStatus
            from app.services.report_service import STATUS_LABELS
            st = ReportStatus(slug=slug, name=STATUS_LABELS[slug])
            db.add(st)
        return db.statuses[slug]

    monkeypatch.setattr("app.services.report_service._get_or_create_category", _get_cat)
    monkeypatch.setattr("app.services.report_service._get_or_create_status", _get_stat)
    app.dependency_overrides[get_db] = lambda: store
    app.dependency_overrides[get_storage_backend] = lambda: storage

    try:
        res = client.post(
            "/api/v1/reports/",
            data={
                "category": "broken_footpaths",
                "title": "Uneven sidewalk near junction",
                "description": "Footpath slabs are broken and block wheelchair access.",
                "location_name": "Kranti Chowk",
                "latitude": "19.8762",
                "longitude": "75.3433",
                "reporter_name": "A. Citizen",
                "reporter_contact": "secret-phone-9999999999",
            },
            files={"image": ("../../evil.png", BytesIO(VALID_PNG_BYTES), "image/png")},
        )
        assert res.status_code == 201
        body = res.json()
        assert body["status"] == "submitted"
        assert body["category"] == "broken_footpaths"
        assert body["has_image"] is True
        assert "reporter_contact" not in body
        assert "secret-phone" not in res.text
        assert len(store.history) == 1
        assert store.history[0].new_status.slug == "submitted"
        # Server-generated UUID filename prevents path traversal
        assert "evil" not in store.images[0].storage_key
        assert (tmp_path / store.images[0].storage_key).exists()
    finally:
        app.dependency_overrides.clear()


def test_submit_report_validation_errors(tmp_path):
    store, storage = _seed_store(tmp_path)
    app.dependency_overrides[get_db] = lambda: store
    app.dependency_overrides[get_storage_backend] = lambda: storage

    try:
        # Missing required fields
        missing_res = client.post("/api/v1/reports/", data={"category": "other"})
        assert missing_res.status_code == 422

        # Invalid coordinates
        coord_res = client.post(
            "/api/v1/reports/",
            data={
                "category": "damaged_roads",
                "title": "Road pothole",
                "description": "Deep pothole near main road intersection.",
                "latitude": "140.0",
                "longitude": "75.3",
            },
        )
        assert coord_res.status_code == 422

        # Invalid category
        cat_res = client.post(
            "/api/v1/reports/",
            data={
                "category": "flying_cars",
                "title": "Invalid category test",
                "description": "This should fail validation cleanly.",
                "location_name": "City Center",
            },
        )
        assert cat_res.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_image_upload_rejects_invalid_type_and_oversized(monkeypatch, tmp_path):
    store, storage = _seed_store(tmp_path)
    monkeypatch.setattr(
        "app.services.report_service._get_or_create_category",
        lambda db, slug: SimpleNamespace(id=uuid4(), slug=slug, name="Other"),
    )
    monkeypatch.setattr(
        "app.services.report_service._get_or_create_status",
        lambda db, slug: SimpleNamespace(id=uuid4(), slug=slug, name="Submitted"),
    )
    app.dependency_overrides[get_db] = lambda: store
    app.dependency_overrides[get_storage_backend] = lambda: storage

    try:
        # Fake SVG disguised as PNG fails magic-byte check
        bad_type = client.post(
            "/api/v1/reports/",
            data={
                "category": "other",
                "title": "Disguised upload test",
                "description": "Testing invalid magic bytes upload rejection.",
                "location_name": "Bus Stand",
            },
            files={"image": ("fake.png", BytesIO(b"<svg><script>alert(1)</script></svg>"), "image/png")},
        )
        assert bad_type.status_code == 415

        # Oversized (> 1024 bytes in test storage) fails with 413
        oversized_bytes = VALID_PNG_BYTES + b"\x00" * 2048
        too_big = client.post(
            "/api/v1/reports/",
            data={
                "category": "other",
                "title": "Oversized upload test",
                "description": "Testing oversized image rejection cleanly.",
                "location_name": "Bus Stand",
            },
            files={"image": ("big.png", BytesIO(oversized_bytes), "image/png")},
        )
        assert too_big.status_code == 413
    finally:
        app.dependency_overrides.clear()


def test_public_listing_filtering_pagination_and_privacy(monkeypatch):
    def _mock_list(db, *, limit, offset, category, status_slug, search):
        items = [
            {
                "id": uuid4(),
                "category": category or "broken_footpaths",
                "category_name": "Broken Footpaths",
                "title": "Sample filtered report",
                "description": "Footpath repair needed near stop.",
                "location_name": "Cidco",
                "latitude": 19.87,
                "longitude": 75.35,
                "reporter_name": "Commuter",
                "status": status_slug or "submitted",
                "status_name": "Submitted",
                "data_status": "community_reported",
                "has_image": False,
                "images": [],
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
            }
        ]
        from app.schemas import PublicReportsListResponse
        return PublicReportsListResponse(
            total=1,
            limit=limit,
            offset=offset,
            items=items,  # type: ignore[arg-type]
        )

    monkeypatch.setattr("app.routers.reports.list_public_reports", _mock_list)
    app.dependency_overrides[get_db] = lambda: SimpleNamespace()
    try:
        res = client.get(
            "/api/v1/reports/?limit=5&offset=0&category=broken_footpaths&status=submitted&q=Cidco"
        )
        assert res.status_code == 200
        body = res.json()
        assert body["limit"] == 5
        assert body["total"] == 1
        assert "reporter_contact" not in body["items"][0]
    finally:
        app.dependency_overrides.clear()


def test_admin_auth_and_lifecycle_transitions(monkeypatch):
    report_id = uuid4()
    cat = SimpleNamespace(id=uuid4(), slug="damaged_roads", name="Damaged Roads")
    submitted_st = SimpleNamespace(id=uuid4(), slug="submitted", name="Submitted")
    review_st = SimpleNamespace(id=uuid4(), slug="under_review", name="Under Review")
    now = datetime.now(timezone.utc)

    fake_report = SimpleNamespace(
        id=report_id,
        title="Damaged road surface",
        description="Large pothole near crossing.",
        location_name="Jalna Road",
        latitude=19.87,
        longitude=75.34,
        reporter_name="Citizen",
        reporter_contact="private@example.com",
        category_id=cat.id,
        category=cat,
        status_id=submitted_st.id,
        status=submitted_st,
        data_status="community_reported",
        images=[],
        status_history=[],
        created_at=now,
        updated_at=now,
    )

    class TransitionDb:
        def scalar(self, _stmt):
            return fake_report

        def add(self, obj):
            obj.id = uuid4()
            obj.changed_at = now
            obj.previous_status = submitted_st
            obj.new_status = review_st
            fake_report.status_history.append(obj)

        def commit(self):
            pass

        def refresh(self, _obj):
            pass

    app.dependency_overrides[get_db] = lambda: TransitionDb()
    monkeypatch.setattr(
        "app.services.report_service._get_or_create_status",
        lambda _db, _slug: review_st,
    )

    try:
        # Unauthorized without token
        monkeypatch.setattr(
            "app.routers.accessibility.get_settings",
            lambda: SimpleNamespace(admin_api_token="admin-secret"),
        )
        unauth = client.get("/api/v1/reports/admin")
        assert unauth.status_code == 401

        # Invalid transition: submitted -> resolved is disallowed directly
        invalid = client.patch(
            f"/api/v1/reports/{report_id}/status",
            headers={"X-Admin-Token": "admin-secret"},
            json={"status": "resolved", "updated_by": "admin"},
        )
        assert invalid.status_code == 400
        assert "Cannot transition" in invalid.json()["detail"]

        # Valid transition: submitted -> under_review creates status history
        valid = client.patch(
            f"/api/v1/reports/{report_id}/status",
            headers={"X-Admin-Token": "admin-secret"},
            json={
                "status": "under_review",
                "updated_by": "admin_1",
                "note": "Assigned for field check.",
            },
        )
        assert valid.status_code == 200
        body = valid.json()
        assert body["status"] == "under_review"
        assert body["reporter_contact"] == "private@example.com"
        assert len(body["status_history"]) == 1
        assert body["status_history"][0]["previous_status"] == "submitted"
        assert body["status_history"][0]["new_status"] == "under_review"
    finally:
        app.dependency_overrides.clear()
