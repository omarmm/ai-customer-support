from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.domain import models  # noqa: F401
from app.domain.models.customer import Customer
from app.domain.models.order import Order, OrderStatus
from app.infrastructure.database.base import Base


@pytest.fixture
def session_factory():
    """In-memory SQLite with production session settings (expire_on_commit on). NOTE: SELECT ... FOR UPDATE is a no-op here, so the
    PostgreSQL concurrency rule (R6) is covered by the existing domain tests."""

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False)
    with factory() as session:
        session.add_all(
            [
                Customer(id=1, name="Alice", email="a@example.com"),
                Customer(id=2, name="Bob", email="b@example.com"),
                Order(id=10, customer_id=1, amount=Decimal("100.00"),
                      status=OrderStatus.DELIVERED,
                      created_at=datetime.now(timezone.utc) - timedelta(days=2)),
                Order(id=11, customer_id=1, amount=Decimal("50.00"),
                      status=OrderStatus.DELIVERED,
                      created_at=datetime.now(timezone.utc) - timedelta(days=90)),
                Order(id=20, customer_id=2, amount=Decimal("75.00"),
                      status=OrderStatus.PAID,
                      created_at=datetime.now(timezone.utc) - timedelta(days=1)),
            ]
        )
        session.commit()
    return factory
