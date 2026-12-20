"""Seed local demo data. Refuses to run outside APP_ENV=local.

    python -m app.devtools.seed
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select

from app.core.config import get_settings
from app.domain.models.customer import Customer
from app.domain.models.order import Order, OrderStatus

CUSTOMERS = {
    "alice@example.com": ("Alice Demo", [
        (Decimal("120.00"), OrderStatus.DELIVERED, 3),
        (Decimal("45.50"), OrderStatus.SHIPPED, 1),
        (Decimal("80.00"), OrderStatus.DELIVERED, 75),
    ]),
    "bob@example.com": ("Bob Demo", [(Decimal("60.00"), OrderStatus.PAID, 2)]),
}


def seed(session_factory) -> list[str]:
    created: list[str] = []
    with session_factory() as session:
        for email, (name, orders) in CUSTOMERS.items():
            customer = session.execute(select(Customer).where(Customer.email == email)).scalar_one_or_none()
            if customer is not None:
                continue
            customer = Customer(name=name, email=email)
            session.add(customer)
            session.flush()
            for amount, status, age_days in orders:
                session.add(Order(
                    customer_id=customer.id, amount=amount, status=status,
                    created_at=datetime.now(timezone.utc) - timedelta(days=age_days),
                ))
            created.append(email)
        session.commit()
    return created


def main() -> None:
    settings = get_settings()
    if settings.app_env != "local":
        raise SystemExit("Refusing to seed: APP_ENV must be 'local'.")
    from app.infrastructure.database.session import SessionLocal

    created = seed(SessionLocal)
    print("Seeded:" if created else "Already seeded.", ", ".join(created))


if __name__ == "__main__":
    main()
