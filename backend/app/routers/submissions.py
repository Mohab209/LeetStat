from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional

from app.models.database import get_db, Submission, Problem
from app.services.sandbox import sandbox
from app.services.statdna_engine import statdna_engine
from app.routers.auth import get_current_user
from app.models.database import User

router = APIRouter(prefix="/submissions", tags=["Submissions"])


class SubmissionCreate(BaseModel):
    problem_id: int
    code: str
    language: str = "python"
    time_spent_seconds: Optional[int] = None


class SubmissionResponse(BaseModel):
    id: int
    problem_id: int
    is_correct: bool
    score: float
    execution_time_ms: Optional[int]
    output: Optional[str]
    error: Optional[str]


@router.post("/", response_model=SubmissionResponse)
async def create_submission(
    data: SubmissionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Problem).where(Problem.id == data.problem_id))
    problem = result.scalar_one_or_none()
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")

    sandbox_result = await sandbox.execute(
        code=data.code,
        language=data.language,
        expected_output=problem.expected_value
    )

    submission = Submission(
        user_id=current_user.id,
        problem_id=data.problem_id,
        code=data.code,
        language=data.language,
        is_correct=sandbox_result.is_correct or False,
        score=sandbox_result.score,
        execution_time_ms=sandbox_result.execution_time_ms,
        error=sandbox_result.error,
        time_spent_seconds=data.time_spent_seconds
    )
    db.add(submission)
    await db.commit()
    await db.refresh(submission)

    problem.attempt_count += 1
    if submission.is_correct:
        problem.solve_count += 1

    await statdna_engine.calculate_dna(db, current_user.id)
    await db.commit()

    return SubmissionResponse(
        id=submission.id,
        problem_id=submission.problem_id,
        is_correct=submission.is_correct,
        score=submission.score,
        execution_time_ms=submission.execution_time_ms,
        output=sandbox_result.output if sandbox_result.success else None,
        error=sandbox_result.error if not sandbox_result.success else None
    )


@router.get("/history")
async def get_submission_history(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Submission, Problem)
        .join(Problem, Submission.problem_id == Problem.id)
        .where(Submission.user_id == current_user.id)
        .order_by(Submission.submitted_at.desc())
        .limit(50)
    )
    rows = result.all()

    return [{
        "id": sub.id,
        "problem_id": sub.problem_id,
        "problem_title": prob.title_ar,
        "is_correct": sub.is_correct,
        "score": sub.score,
        "language": sub.language.value,
        "submitted_at": sub.submitted_at.isoformat()
    } for sub, prob in rows]
