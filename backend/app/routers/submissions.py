from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional

from app.models.database import get_db, Submission, Problem
from app.services.sandbox import sandbox
from app.services.step_evaluator import step_evaluator
from app.services.statdna_engine import statdna_engine
from app.routers.auth import get_current_user
from app.models.database import User

router = APIRouter(prefix="/submissions", tags=["Submissions"])


class SubmissionCreate(BaseModel):
    problem_id: int
    answer_type: str = "code"  # mcq | fill_in | code
    answer: Optional[str] = None       # selected MCQ option, or fill-in value
    manual_steps: Optional[str] = None  # user's handwritten solution steps
    code: Optional[str] = None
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
    ai_step_score: Optional[float] = None
    ai_step_feedback: Optional[str] = None


def _grade_fill_in(answer: Optional[str], expected: Optional[str]) -> tuple[bool, float]:
    if not answer or expected is None:
        return False, 0.0
    try:
        answer_val = float(answer.strip())
        expected_val = float(expected.strip())
        tolerance = abs(expected_val) * 0.01 if expected_val != 0 else 0.01
        is_correct = abs(answer_val - expected_val) <= tolerance
        if is_correct:
            return True, 100.0
        error_ratio = abs(answer_val - expected_val) / abs(expected_val) if expected_val != 0 else abs(answer_val)
        return False, round(max(0.0, 100 * (1 - error_ratio)), 1)
    except ValueError:
        is_correct = answer.strip() == expected.strip()
        return is_correct, 100.0 if is_correct else 0.0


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

    output, error, execution_time_ms = None, None, None

    # --- Grade the answer itself, based on the answer type ---
    if data.answer_type == "mcq":
        is_correct = bool(data.answer and problem.correct_answer and data.answer.strip() == problem.correct_answer.strip())
        answer_score = 100.0 if is_correct else 0.0

    elif data.answer_type == "fill_in":
        is_correct, answer_score = _grade_fill_in(data.answer, problem.expected_value)

    else:  # "code" — Python/R, for hard/large-dataset problems
        if not data.code:
            raise HTTPException(status_code=400, detail="Code is required for code submissions")
        sandbox_result = await sandbox.execute(
            code=data.code,
            language=data.language,
            expected_output=problem.expected_value
        )
        is_correct = sandbox_result.is_correct or False
        answer_score = sandbox_result.score
        output = sandbox_result.output if sandbox_result.success else None
        error = sandbox_result.error if not sandbox_result.success else None
        execution_time_ms = sandbox_result.execution_time_ms

    # --- Grade the manual solution steps, if the user wrote any ---
    ai_step_score, ai_step_feedback = None, None
    if data.manual_steps and data.manual_steps.strip():
        question_text = problem.question_en if current_user.preferred_lang.value == "en" and problem.question_en else problem.question
        steps_text = problem.solution_steps_en if current_user.preferred_lang.value == "en" and problem.solution_steps_en else problem.solution_steps
        try:
            step_result = await step_evaluator.evaluate(
                question=question_text,
                correct_steps=steps_text or [],
                correct_answer=problem.correct_answer or problem.expected_value or "",
                user_steps=data.manual_steps,
                language=current_user.preferred_lang.value,
            )
            ai_step_score = step_result["score"]
            ai_step_feedback = step_result["feedback"]
        except Exception:
            ai_step_score, ai_step_feedback = None, None

    # --- Combine into a final score: answer correctness weighted higher than steps ---
    if ai_step_score is not None:
        final_score = round(0.7 * answer_score + 0.3 * ai_step_score, 1)
    else:
        final_score = round(answer_score, 1)

    submission = Submission(
        user_id=current_user.id,
        problem_id=data.problem_id,
        code=data.code,
        language=data.language if data.answer_type == "code" else "python",
        answer_type=data.answer_type,
        selected_answer=data.answer,
        manual_steps=data.manual_steps,
        ai_step_score=ai_step_score,
        ai_step_feedback=ai_step_feedback,
        is_correct=is_correct,
        score=final_score,
        execution_time_ms=execution_time_ms,
        error=error,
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
        output=output,
        error_message=error,
        ai_step_score=ai_step_score,
        ai_step_feedback=ai_step_feedback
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
