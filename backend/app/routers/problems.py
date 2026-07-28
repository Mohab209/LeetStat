from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List, Optional
from pydantic import BaseModel

from app.models.database import get_db, Problem, Submission, Difficulty
from app.services.ai_generator import ai_generator
from app.services.recommender import recommender
from app.routers.auth import get_current_user
from app.models.database import User

router = APIRouter(prefix="/problems", tags=["Problems"])


class ProblemListResponse(BaseModel):
    id: int
    title: str
    title_en: str
    difficulty: str
    topic: str
    subtopic: Optional[str]
    tags: List[str]
    is_ai_generated: bool
    solve_count: int
    attempt_count: int


class ProblemDetailResponse(BaseModel):
    id: int
    title: str
    title_en: str
    description: str
    description_en: str
    difficulty: str
    topic: str
    subtopic: Optional[str]
    tags: List[str]
    dataset: Optional[dict]
    question: str
    question_en: Optional[str]
    options: Optional[List[str]]
    hint: Optional[str]
    hint_en: Optional[str]
    is_ai_generated: bool


class ProblemGenerateRequest(BaseModel):
    topic: str
    difficulty: str


class ProblemGenerateResponse(BaseModel):
    id: int
    title: str
    difficulty: str
    topic: str
    is_ai_generated: bool


@router.get("/", response_model=List[ProblemListResponse])
async def list_problems(
    topic: Optional[str] = None,
    difficulty: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """قائمة المسائل مع فلترة"""
    query = select(Problem)

    if topic:
        query = query.where(Problem.topic == topic)

    if difficulty:
        query = query.where(Problem.difficulty == difficulty)

    if search:
        search_filter = or_(
            Problem.title_ar.ilike(f"%{search}%"),
            Problem.title_en.ilike(f"%{search}%"),
            Problem.tags.contains([search])
        )
        query = query.where(search_filter)

    # Pagination
    offset = (page - 1) * limit
    query = query.offset(offset).limit(limit).order_by(Problem.created_at.desc())

    result = await db.execute(query)
    problems = result.scalars().all()

    return [ProblemListResponse(
        id=p.id,
        title=p.title_ar,
        title_en=p.title_en,
        difficulty=p.difficulty.value,
        topic=p.topic,
        subtopic=p.subtopic,
        tags=p.tags or [],
        is_ai_generated=p.is_ai_generated,
        solve_count=p.solve_count,
        attempt_count=p.attempt_count
    ) for p in problems]


@router.get("/recommended", response_model=List[ProblemListResponse])
async def get_recommended_problems(
    count: int = Query(5, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """المسائل المقترحة بناءً على StatDNA"""
    problems = await recommender.get_next_problems(db, current_user.id, count)
    return [ProblemListResponse(
        id=p["id"],
        title=p["title"],
        title_en=p.get("title_en", p["title"]),
        difficulty=p["difficulty"],
        topic=p["topic"],
        subtopic=p.get("subtopic"),
        tags=p.get("tags", []),
        is_ai_generated=p.get("is_ai_generated", False),
        solve_count=p.get("solve_count", 0),
        attempt_count=p.get("attempt_count", 0)
    ) for p in problems]


@router.get("/{problem_id}", response_model=ProblemDetailResponse)
async def get_problem(
    problem_id: int,
    db: AsyncSession = Depends(get_db)
):
    """تفاصيل مسألة واحدة"""
    result = await db.execute(select(Problem).where(Problem.id == problem_id))
    problem = result.scalar_one_or_none()

    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")

    return ProblemDetailResponse(
        id=problem.id,
        title=problem.title_ar,
        title_en=problem.title_en,
        description=problem.description_ar,
        description_en=problem.description_en,
        difficulty=problem.difficulty.value,
        topic=problem.topic,
        subtopic=problem.subtopic,
        tags=problem.tags or [],
        dataset=problem.dataset,
        question=problem.question,
        question_en=problem.question_en,
        options=problem.options,
        hint=problem.hint,
        hint_en=problem.hint_en,
        is_ai_generated=problem.is_ai_generated
    )


@router.post("/generate", response_model=ProblemGenerateResponse)
async def generate_problem(
    req: ProblemGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """توليد مسألة جديدة بالـ AI"""

    # Get user DNA for context
    from app.models.database import StatDNA
    dna_result = await db.execute(
        select(StatDNA).where(StatDNA.user_id == current_user.id)
    )
    dna = dna_result.scalar_one_or_none()

    user_dna = None
    if dna:
        user_dna = {
            "weak_topics": dna.weak_topics or [],
            "strong_topics": dna.strong_topics or [],
            "topic_scores": dna.topic_scores or {}
        }

    # Generate
    try:
        generated = await ai_generator.generate_problem(
            topic=req.topic,
            difficulty=req.difficulty,
            language=current_user.preferred_lang.value,
            user_dna=user_dna
        )

        # Validate
        is_valid = await ai_generator.validate_problem(generated)
        if not is_valid:
            raise HTTPException(status_code=500, detail="Generated problem failed validation")

        # Save
        problem = Problem(
            title_ar=generated["title"],
            title_en=generated["title_en"],
            description_ar=generated["description"],
            description_en=generated["description_en"],
            difficulty=req.difficulty,
            topic=generated["topic"],
            subtopic=generated.get("subtopic"),
            tags=generated.get("tags", []),
            is_ai_generated=True,
            ai_model_used=generated.get("ai_model_used"),
            dataset=generated.get("dataset"),
            question=generated["question"],
            question_en=generated.get("question_en"),
            options=generated.get("options"),
            correct_answer=generated.get("correct_answer"),
            hint=generated.get("hint"),
            hint_en=generated.get("hint_en"),
            solution_steps=generated.get("solution_steps", []),
            solution_steps_en=generated.get("solution_steps_en", []),
            expected_value=generated.get("expected_value"),
            validation_code=generated.get("validation_code", "")
        )
        db.add(problem)
        await db.commit()
        await db.refresh(problem)

        return ProblemGenerateResponse(
            id=problem.id,
            title=problem.title_ar,
            difficulty=problem.difficulty.value,
            topic=problem.topic,
            is_ai_generated=True
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI generation failed: {str(e)}")


@router.get("/topics/list")
async def list_topics():
    """قائمة المواضيع الإحصائية"""
    return {
        "topics": [
            {"id": "descriptive_stats", "name_ar": "الإحصاء الوصفي", "name_en": "Descriptive Statistics"},
            {"id": "probability", "name_ar": "الاحتمالات", "name_en": "Probability"},
            {"id": "distributions", "name_ar": "التوزيعات الاحتمالية", "name_en": "Probability Distributions"},
            {"id": "hypothesis_testing", "name_ar": "اختبارات الفرضيات", "name_en": "Hypothesis Testing"},
            {"id": "regression", "name_ar": "الانحدار والارتباط", "name_en": "Regression & Correlation"},
            {"id": "anova", "name_ar": "تحليل التباين", "name_en": "ANOVA"},
            {"id": "experimental_design", "name_ar": "التصميم التجريبي", "name_en": "Experimental Design"},
            {"id": "bayesian", "name_ar": "الإحصاء البايزي", "name_en": "Bayesian Statistics"},
            {"id": "time_series", "name_ar": "السلاسل الزمنية", "name_en": "Time Series"}
        ]
    }
