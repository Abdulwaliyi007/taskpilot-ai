import pytest
import database


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    """Create an isolated database for each test."""

    temporary_db = tmp_path / "test_taskpilot.db"

    monkeypatch.setattr(
        database,
        "DB_PATH",
        temporary_db
    )

    database.initialize_database()

    return temporary_db