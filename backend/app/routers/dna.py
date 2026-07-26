from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.database import get_db
from app.services.statdna_engine import statdna_engine
from app.routers.auth import get_current_user
from app.models.database import User

router = APIRouter(prefix="/dna", tags=["StatDNA"])


@router.get("/")
async def get_dna(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    dna = await statdna_engine.calculate_dna(db, current_user.id)
    return statdna_engine.get_dna_summary(dna)


@router.get("/daily-challenge")
async def get_daily_challenge(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    from app.services.recommender import recommender
    challenge = await recommender.get_daily_challenge(db, current_user.id)
    return challenge or {"message": "No challenge available today"}
