from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from leaseguard.app import create_app


@pytest.fixture
def client_for(tmp_path):
    @contextmanager
    def open_mode(mode):
        with TestClient(create_app(mode, tmp_path / f"{mode}.db")) as client:
            yield client

    return open_mode
