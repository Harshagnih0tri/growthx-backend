"""Demo accounts: let a visitor try the app without signing up.

Every visitor gets a separate account, so nobody sees another visitor's changes.
Accounts older than a day are deleted when the next visitor arrives.
"""

import logging
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.daily_progress import DailyProgress
from app.models.goal import Goal
from app.models.habit import Habit
from app.models.profile import Profile
from app.models.user import User
from app.repositories.document_repository import add_chunks, create_document
from app.services.document_service import _chunk_text
from app.services.embedding_service import embed_texts

logger = logging.getLogger(__name__)

DEMO_DOMAIN = "demo.growthx.app"
DEMO_LIFETIME = timedelta(days=1)
MAX_DEMO_ACCOUNTS = 200  # stops someone from filling the free database

SAMPLE_PLAN = Path(__file__).parent.parent / "data" / "sample_plan.txt"

HABITS = [
    ("Solve 3 coding problems", "Write down the pattern behind each one"),
    ("Gym", "Chest, back, legs, shoulders"),
    ("Drink 3 litres of water", "First bottle before 10 am"),
    ("Sleep by 11:30 pm", "Phone stays in the kitchen"),
]

# study hours, gym, walk, water, sleep, weight. Today first, then the days before it.
WEEK = [
    (1.5, True, False, 1.5, 7.5, 71.8),
    (3.0, True, True, 3.0, 7.0, 71.9),
    (2.5, False, True, 2.5, 7.5, 72.0),
    (3.5, True, False, 3.2, 6.5, 72.1),
    (2.0, False, True, 2.0, 8.0, 72.3),
    (3.0, True, True, 2.8, 7.0, 72.4),
    (1.0, False, False, 1.8, 6.0, 72.6),
]

_plan: tuple[list[str], list[list[float]]] | None = None


def _get_plan() -> tuple[list[str], list[list[float]]]:
    """Embed the sample document once and reuse it, so a demo login costs no API call."""
    global _plan
    if _plan is None:
        chunks = _chunk_text(SAMPLE_PLAN.read_text(encoding="utf-8"))
        _plan = (chunks, embed_texts(chunks))
    return _plan


def _delete_old_accounts(db: Session) -> None:
    cutoff = datetime.now(timezone.utc) - DEMO_LIFETIME
    old = db.query(User).filter(User.email.endswith(f"@{DEMO_DOMAIN}"), User.created_at < cutoff)
    for user in old:
        db.delete(user)
    db.commit()


def create_demo_account(db: Session) -> str:
    """Create a demo user with a week of sample data and return an access token."""
    _delete_old_accounts(db)
    if db.query(User).filter(User.email.endswith(f"@{DEMO_DOMAIN}")).count() >= MAX_DEMO_ACCOUNTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="The demo is busy right now. Please sign up or try again tomorrow.",
        )

    user = User(
        name="Demo User",
        email=f"{uuid.uuid4().hex}@{DEMO_DOMAIN}",
        hashed_password=hash_password(secrets.token_urlsafe(24)),  # nobody knows it, so only the token works
    )
    user.habits = [Habit(name=name, description=description) for name, description in HABITS]
    user.goal = Goal(target_weight=70, daily_study_goal=3, daily_water_goal=3, daily_sleep_goal=7.5)
    user.profile = Profile(age=22, gender="male", height=175, weight=71.8)
    user.daily_progress = [
        DailyProgress(
            progress_date=date.today() - timedelta(days=days_ago),
            study_hours=study,
            gym_completed=gym,
            walk_completed=walk,
            water_intake=water,
            sleep_hours=sleep,
            weight=weight,
        )
        for days_ago, (study, gym, walk, water, sleep, weight) in enumerate(WEEK)
    ]
    db.add(user)
    db.commit()

    try:
        chunks, embeddings = _get_plan()
    except Exception:
        # The rest of the demo still works if the embeddings API is down.
        logger.exception("Could not embed the sample plan for the demo")
    else:
        document = create_document(db, user.id, "twelve-week-plan.txt")
        add_chunks(db, document.id, user.id, chunks, embeddings)

    return create_access_token(data={"sub": user.email})
