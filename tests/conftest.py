import os
import pytest
import mongomock
from unittest.mock import patch

# Patch MongoClient at import time, before any test module is collected.
# Test files that import database code at module level would otherwise
# trigger a real connection attempt in database/databaseConfig.py.
_mongo_patch = patch('pymongo.MongoClient', mongomock.MongoClient)
_mongo_patch.start()

from utils.jwt_auth import create_access_token  # noqa: E402

TEST_SECRET_KEY = 'test-secret-key-minimum-32-chars-long-for-pytest'
os.environ['FLASK_SECRET_KEY'] = TEST_SECRET_KEY
os.environ['JWT_SECRET'] = TEST_SECRET_KEY
# Required by Config.validate_config(); MongoClient is mocked, so no real DB is used.
os.environ.setdefault('MONGODB_URI', 'mongodb://localhost:27017/')
os.environ.setdefault('CORS_ORIGINS', 'http://localhost:5173')


@pytest.fixture(scope='session', autouse=True)
def mock_mongo_client_session():
    yield
    _mongo_patch.stop()


@pytest.fixture(autouse=True)
def mock_db(mock_mongo_client_session):
    from database.databaseConfig import db
    # ensure a clean state before each test
    for collection in db.list_collection_names():
        db[collection].delete_many({})

    yield db


@pytest.fixture
def app(mock_mongo_client_session):
    # app was imported lazily so the mongo patch is already active at import time.
    from app import app as flask_app
    flask_app.config.update({
        "TESTING": True,
        "SECRET_KEY": TEST_SECRET_KEY,
    })
    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def runner(app):
    return app.test_cli_runner()


@pytest.fixture
def admin_token(app):
    with app.app_context():
        return create_access_token(user_id="mock_admin_id", role="admin")