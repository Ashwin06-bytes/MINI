"""Small SQLAlchemy repository helpers and demo seed functions."""

from __future__ import annotations

from sqlalchemy.orm import Session

from fedguard.db.models import BankClient, Institution


def seed_demo_data(session: Session) -> list[Institution]:
    """Create five clearly local demo institutions without transaction rows."""
    existing = session.query(Institution).count()
    if existing:
        return list(session.query(Institution).order_by(Institution.code).all())

    institutions: list[Institution] = []
    for name in ("alpha", "beta", "gamma", "delta", "epsilon"):
        institution = Institution(
            code=f"bank_{name}",
            name=name.title(),
            region="US-East",
            status="online",
        )
        institution.bank_clients = [
            BankClient(
                client_key=f"bank_{name}",
                name=name.title(),
                region="US-East",
                status="online",
                samples_count=0,
                local_auc_pr=0.0,
                drift_score=0.0,
            )
        ]
        institutions.append(institution)
        session.add(institution)
    session.commit()
    return institutions
