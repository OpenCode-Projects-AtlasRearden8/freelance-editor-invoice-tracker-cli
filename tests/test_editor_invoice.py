import pytest
import tempfile
import os
import json
from datetime import date, timedelta

from editor_invoice.models import Project, compute_aging_bands, aging_band_for
from editor_invoice.storage import Storage
from editor_invoice.reports import (
    aging_report_markdown,
    aging_report_json,
    client_summary_markdown,
    client_summary_json,
    all_clients_summary_markdown,
)
from editor_invoice.ai import template_followup


@pytest.fixture
def temp_data_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        old_env = os.environ.get("EDITOR_INVOICE_DATA_DIR")
        os.environ["EDITOR_INVOICE_DATA_DIR"] = tmpdir
        yield tmpdir
        if old_env is not None:
            os.environ["EDITOR_INVOICE_DATA_DIR"] = old_env
        else:
            del os.environ["EDITOR_INVOICE_DATA_DIR"]


@pytest.fixture
def sample_projects():
    today = date.today()
    return [
        Project(
            id="proj-1",
            client_name="Acme Corp",
            manuscript_title="Novel Draft",
            service_type="developmental_edit",
            word_count=80000,
            rate_tier="standard",
            rate_per_word=0.02,
            deadline=today + timedelta(days=30),
            payment_terms="Net 30",
            status="in_progress",
            invoice_status="unpaid",
            invoice_date=today - timedelta(days=10),
            due_date=today - timedelta(days=5),
            amount=1600.00,
            notes="First project",
        ),
        Project(
            id="proj-2",
            client_name="Acme Corp",
            manuscript_title="Short Story",
            service_type="copy_edit",
            word_count=5000,
            rate_tier="premium",
            rate_per_word=0.035,
            deadline=today + timedelta(days=15),
            payment_terms="Net 15",
            status="invoiced",
            invoice_status="unpaid",
            invoice_date=today - timedelta(days=20),
            due_date=today - timedelta(days=5),
            amount=175.00,
        ),
        Project(
            id="proj-3",
            client_name="Beta Press",
            manuscript_title="Technical Manual",
            service_type="proofread",
            word_count=30000,
            rate_tier="rush",
            rate_per_word=0.06,
            deadline=today + timedelta(days=10),
            payment_terms="Net 30",
            status="completed",
            invoice_status="paid",
            invoice_date=today - timedelta(days=40),
            due_date=today - timedelta(days=10),
            amount=1800.00,
        ),
    ]


class TestModels:
    def test_project_compute_amount(self):
        p = Project(
            id="test-1",
            client_name="Test",
            manuscript_title="Test Book",
            service_type="copy_edit",
            word_count=10000,
            rate_tier="standard",
            rate_per_word=0.02,
        )
        assert p.compute_amount() == 200.00

    def test_aging_band_current(self):
        band = aging_band_for(-5)
        assert band.label == "Current"

    def test_aging_band_1_30(self):
        band = aging_band_for(15)
        assert band.label == "1-30 days"

    def test_aging_band_31_60(self):
        band = aging_band_for(45)
        assert band.label == "31-60 days"

    def test_aging_band_61_90(self):
        band = aging_band_for(75)
        assert band.label == "61-90 days"

    def test_aging_band_90_plus(self):
        band = aging_band_for(120)
        assert band.label == "90+ days"

    def test_compute_aging_bands(self, sample_projects):
        bands = compute_aging_bands(sample_projects)
        # proj-1 and proj-2 are 5 days overdue (1-30 days)
        # proj-3 is 10 days overdue (paid, but still counts in aging?)
        # The function counts all projects with due_date, regardless of paid status
        band_1_30 = next(b for b in bands if b.label == "1-30 days")
        assert band_1_30.count >= 2


class TestStorage:
    def test_add_and_get(self, temp_data_dir):
        storage = Storage()
        p = Project(
            id="proj-new",
            client_name="Test Client",
            manuscript_title="Test Manuscript",
            service_type="copy_edit",
            word_count=1000,
            rate_tier="standard",
            rate_per_word=0.02,
            amount=20.00,
        )
        storage.add(p)
        retrieved = storage.get("proj-new")
        assert retrieved is not None
        assert retrieved.client_name == "Test Client"
        assert retrieved.word_count == 1000

    def test_list_all(self, temp_data_dir, sample_projects):
        storage = Storage()
        for p in sample_projects:
            storage.add(p)
        all_projs = storage.list_all()
        assert len(all_projs) == 3

    def test_update(self, temp_data_dir):
        storage = Storage()
        p = Project(
            id="proj-upd",
            client_name="Original",
            manuscript_title="Title",
            service_type="copy_edit",
            word_count=1000,
            rate_tier="standard",
            rate_per_word=0.02,
            amount=20.00,
        )
        storage.add(p)
        updated = storage.update("proj-upd", word_count=2000, status="submitted")
        assert updated is not None
        assert updated.word_count == 2000
        assert updated.status == "submitted"

    def test_remove(self, temp_data_dir):
        storage = Storage()
        p = Project(
            id="proj-del",
            client_name="ToDelete",
            manuscript_title="Title",
            service_type="copy_edit",
            word_count=1000,
            rate_tier="standard",
            rate_per_word=0.02,
            amount=20.00,
        )
        storage.add(p)
        removed = storage.remove("proj-del")
        assert removed is not None
        assert storage.get("proj-del") is None

    def test_aging_report(self, temp_data_dir, sample_projects):
        storage = Storage()
        for p in sample_projects:
            storage.add(p)
        report = storage.aging_report()
        assert "total_unpaid" in report
        assert "bands" in report
        assert len(report["bands"]) == 5

    def test_client_summary(self, temp_data_dir, sample_projects):
        storage = Storage()
        for p in sample_projects:
            storage.add(p)
        summary = storage.client_summary("Acme Corp")
        assert summary["client_name"] == "Acme Corp"
        assert summary["project_count"] == 2
        assert summary["total_words"] == 85000
        assert summary["unpaid"] == 1775.00
        assert summary["paid"] == 0.00

    def test_client_summary_paid(self, temp_data_dir, sample_projects):
        storage = Storage()
        for p in sample_projects:
            storage.add(p)
        summary = storage.client_summary("Beta Press")
        assert summary["paid"] == 1800.00
        assert summary["unpaid"] == 0.00


class TestReports:
    def test_aging_report_markdown(self, temp_data_dir, sample_projects):
        storage = Storage()
        for p in sample_projects:
            storage.add(p)
        md = aging_report_markdown(storage)
        assert "Invoice Aging Report" in md
        assert "Total Unpaid" in md
        assert "| Band | Count | Amount |" in md

    def test_aging_report_json(self, temp_data_dir, sample_projects):
        storage = Storage()
        for p in sample_projects:
            storage.add(p)
        js = aging_report_json(storage)
        data = json.loads(js)
        assert "total_unpaid" in data
        assert "bands" in data

    def test_client_summary_markdown(self, temp_data_dir, sample_projects):
        storage = Storage()
        for p in sample_projects:
            storage.add(p)
        md = client_summary_markdown(storage, "Acme Corp")
        assert "Client Summary: Acme Corp" in md
        assert "Novel Draft" in md
        assert "Short Story" in md

    def test_client_summary_json(self, temp_data_dir, sample_projects):
        storage = Storage()
        for p in sample_projects:
            storage.add(p)
        js = client_summary_json(storage, "Acme Corp")
        data = json.loads(js)
        assert data["client_name"] == "Acme Corp"

    def test_all_clients_summary_markdown(self, temp_data_dir, sample_projects):
        storage = Storage()
        for p in sample_projects:
            storage.add(p)
        md = all_clients_summary_markdown(storage)
        assert "Acme Corp" in md
        assert "Beta Press" in md


class TestTemplateFollowup:
    def test_template_followup_includes_key_info(self, sample_projects):
        proj = sample_projects[0]
        email = template_followup(proj)
        assert proj.client_name in email
        assert proj.manuscript_title in email
        assert f"${proj.amount:.2f}" in email
        assert proj.service_type in email
        assert "Follow-up" in email


if __name__ == "__main__":
    pytest.main([__file__, "-v"])