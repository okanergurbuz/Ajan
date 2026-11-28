import pytest

from app.config import Settings
from app.db.repo import Repo


@pytest.fixture
def settings(tmp_path):
    return Settings(model_name="test-model", price_input_per_mtok=3.0,
                    price_output_per_mtok=15.0, db_path=tmp_path / "test.db")


@pytest.fixture
def repo(settings):
    r = Repo(settings.db_path)
    yield r
    r.close()
