import os
import tempfile
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from database import Base, get_db
from main import app
import models


@pytest.fixture(scope="function")
def db_engine():
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()
    try:
        os.unlink(db_path)
    except OSError:
        pass


@pytest.fixture(scope="function")
def db_session(db_engine):
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=db_engine
    )
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def sample_item(db_session):
    item = models.Item(
        series="The Monsters",
        style_id="TM-001",
        name="Labubu 基础款",
        rarity="常规",
        acquisition_method="盲盒",
        purchase_price=69.0,
        status="在库",
    )
    db_session.add(item)
    db_session.commit()
    db_session.refresh(item)
    return item


@pytest.fixture(scope="function")
def hidden_item(db_session):
    item = models.Item(
        series="The Monsters",
        style_id="TM-H01",
        name="Labubu 隐藏款",
        rarity="隐藏",
        acquisition_method="盲盒",
        purchase_price=69.0,
        status="在库",
        batch_no="AB202601-01",
    )
    db_session.add(item)
    db_session.commit()
    db_session.refresh(item)
    return item
