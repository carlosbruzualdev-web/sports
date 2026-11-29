"""
Test suite for API endpoints.
"""

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.main import create_app
from app.db.database import Base, get_session
from app.db.models import Sport, League


# Test database setup
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def test_db():
    """Create test database."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        echo=False,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    yield async_session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(test_db):
    """Create test client."""
    app = create_app()

    async def override_get_session():
        async with test_db() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_health_check(client):
    """Test health check endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_create_sport(client, test_db):
    """Test creating a sport."""
    async with test_db() as session:
        # Seed database
        sport = Sport(
            code="football",
            name="Football",
            outcome_format="1X2",
        )
        session.add(sport)
        await session.commit()

    response = await client.get("/v1/sports")
    assert response.status_code == 200
    sports = response.json()
    assert len(sports) == 1
    assert sports[0]["code"] == "football"


@pytest.mark.asyncio
async def test_get_sport_by_id(client, test_db):
    """Test getting a sport by ID."""
    async with test_db() as session:
        sport = Sport(
            code="basketball",
            name="Basketball",
            outcome_format="MONEYLINE",
        )
        session.add(sport)
        await session.commit()
        sport_id = sport.id

    response = await client.get(f"/v1/sports/{sport_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Basketball"


@pytest.mark.asyncio
async def test_list_sports_empty(client):
    """Test listing sports when none exist."""
    response = await client.get("/v1/sports")
    assert response.status_code == 200
    assert response.json() == []
