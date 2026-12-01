"""Pytest configuration and fixtures."""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from freq_app.core.config import settings
from freq_app.core.database import Base, get_db as get_session
from freq_app.main import app
from freq_app.models.user import User
from freq_app.services.auth import AuthService


# Test database URL (in-memory SQLite)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


# pytest-asyncio provides event_loop fixture automatically
# Don't override it - let pytest-asyncio handle it


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    """Create test database engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def test_session(test_engine) -> AsyncSession:
    """Create test database session."""
    async_session = async_sessionmaker(test_engine, expire_on_commit=False)
    async with async_session() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def client(test_session) -> AsyncClient:
    """Create test client with overridden database session."""

    async def override_get_session():
        yield test_session

    app.dependency_overrides[get_session] = override_get_session

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        yield client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def auth_service(test_session) -> AuthService:
    """Create auth service for testing."""
    return AuthService(test_session)


@pytest_asyncio.fixture(scope="function")
async def test_user(test_session, auth_service) -> User:
    """Create a test user via quick start with known device secret."""
    # Use a known device secret for testing
    user = User(
        display_name="TestUser",
        device_secret_hash=AuthService(test_session).hash_device_secret("test-device-secret-123"),
        recovery_code_hash=None,
        gender="woman",
        age=25,
        city="New York",
        is_active=True,
    )
    test_session.add(user)
    await test_session.flush()
    await test_session.refresh(user)

    # Create default preferences only - tests will create profile/emotional as needed
    from freq_app.models.preference import Preference
    default_prefs = Preference(
        user_id=user.id,
        min_age=18,
        max_age=99,
        genders_of_interest=["everyone"],
        cities_of_interest=[],
        max_distance_km=50,
    )
    test_session.add(default_prefs)
    await test_session.commit()
    return user


@pytest_asyncio.fixture(scope="function")
async def auth_headers(client, test_user) -> dict:
    """Get authentication headers for test user using device secret."""
    response = await client.post("/auth/device-secret", json={
        "device_secret": "test-device-secret-123"
    })
    assert response.status_code == 200, f"Auth failed: {response.text}"
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture(scope="function")
async def second_user(test_session) -> User:
    """Create a second test user with known device secret."""
    auth_svc = AuthService(test_session)
    user = User(
        display_name="TestUser2",
        device_secret_hash=auth_svc.hash_device_secret("test-device-secret-456"),
        recovery_code_hash=None,
        gender="man",
        age=27,
        city="Los Angeles",
        is_active=True,
    )
    test_session.add(user)
    await test_session.flush()
    await test_session.refresh(user)

    # Create default preferences only - tests will create profile/emotional as needed
    from freq_app.models.preference import Preference
    default_prefs = Preference(
        user_id=user.id,
        min_age=18,
        max_age=99,
        genders_of_interest=["everyone"],
        cities_of_interest=[],
        max_distance_km=50,
    )
    test_session.add(default_prefs)
    await test_session.commit()
    return user


@pytest_asyncio.fixture(scope="function")
async def second_user_auth_headers(client, second_user) -> dict:
    """Get authentication headers for second test user."""
    response = await client.post("/auth/device-secret", json={
        "device_secret": "test-device-secret-456"
    })
    assert response.status_code == 200, f"Auth failed: {response.text}"
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}