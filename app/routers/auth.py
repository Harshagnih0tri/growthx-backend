"""Authentication endpoints: register and login."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.user import UserCreate, UserLogin, UserRead, Token
from app.services.auth_service import register_user, authenticate_user
from app.services.demo_service import create_demo_account

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    return register_user(db, payload)


@router.post("/login", response_model=Token)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    access_token = authenticate_user(db, payload)
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/demo", response_model=Token, status_code=status.HTTP_201_CREATED)
def demo(db: Session = Depends(get_db)):
    """Open a temporary account with sample data, no sign-up needed."""
    return {"access_token": create_demo_account(db), "token_type": "bearer"}
