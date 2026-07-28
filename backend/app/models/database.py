from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, 
    JSON, ForeignKey, Text, ARRAY, Index, Enum
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime
import enum

from app.config import get_settings

settings = get_settings()

Base = declarative_base()

# Enums
class Difficulty(str, enum.Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"

class UserPhase(str, enum.Enum):
    COLD_START = "cold_start"
    ADAPTIVE = "adaptive"
    ADVANCED = "advanced"

class ProblemLanguage(str, enum.Enum):
    AR = "ar"
    EN = "en"

class CodeLanguage(str, enum.Enum):
    PYTHON = "python"
    R = "r"
    EXCEL = "excel"

# ============== MODELS ==============

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    preferred_lang = Column(Enum(ProblemLanguage), default=ProblemLanguage.AR)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    stat_dna = relationship("StatDNA", back_populates="user", uselist=False, cascade="all, delete-orphan")
    submissions = relationship("Submission", back_populates="user", cascade="all, delete-orphan")
    progress = relationship("UserProgress", back_populates="user", cascade="all, delete-orphan")
    achievements = relationship("UserAchievement", back_populates="user", cascade="all, delete-orphan")

class StatDNA(Base):
    __tablename__ = "stat_dna"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)

    # Topic scores (0-100)
    topic_scores = Column(JSON, default=lambda: {
        "descriptive_stats": 0.0,
        "probability": 0.0,
        "distributions": 0.0,
        "hypothesis_testing": 0.0,
        "regression": 0.0,
        "anova": 0.0,
        "experimental_design": 0.0,
        "bayesian": 0.0,
        "time_series": 0.0
    })

    weak_topics = Column(ARRAY(String), default=list)
    strong_topics = Column(ARRAY(String), default=list)

    total_solved = Column(Integer, default=0)
    total_attempts = Column(Integer, default=0)
    current_streak = Column(Integer, default=0)
    max_streak = Column(Integer, default=0)

    phase = Column(Enum(UserPhase), default=UserPhase.COLD_START)

    # Engagement metrics
    total_time_spent_seconds = Column(Integer, default=0)
    avg_time_per_problem_seconds = Column(Float, default=0.0)

    last_calculated_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    last_activity_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="stat_dna")

    __table_args__ = (
        Index('idx_dna_phase', 'phase'),
        Index('idx_dna_last_activity', 'last_activity_at'),
    )

class Problem(Base):
    __tablename__ = "problems"

    id = Column(Integer, primary_key=True, index=True)

    # Titles
    title_ar = Column(String(500), nullable=False)
    title_en = Column(String(500), nullable=False)

    # Descriptions
    description_ar = Column(Text, nullable=False)
    description_en = Column(Text, nullable=False)

    # Metadata
    difficulty = Column(Enum(Difficulty), nullable=False, index=True)
    topic = Column(String(100), nullable=False, index=True)
    subtopic = Column(String(100), nullable=True, index=True)
    tags = Column(ARRAY(String), default=list)

    # AI Generation
    is_ai_generated = Column(Boolean, default=False, index=True)
    ai_model_used = Column(String(100), nullable=True)

    # Content
    dataset = Column(JSON, nullable=True)  # Structured dataset
    question = Column(Text, nullable=False)          # Arabic
    question_en = Column(Text, nullable=True)        # English
    options = Column(JSON, nullable=True)  # For MCQ problems
    correct_answer = Column(Text, nullable=True)
    hint = Column(Text, nullable=True)                # Arabic
    hint_en = Column(Text, nullable=True)              # English
    solution_steps = Column(JSON, nullable=True)       # Arabic
    solution_steps_en = Column(JSON, nullable=True)    # English
    expected_value = Column(Text, nullable=True)

    # Validation
    validation_code = Column(Text, nullable=True)

    # Stats
    solve_count = Column(Integer, default=0)
    attempt_count = Column(Integer, default=0)
    avg_score = Column(Float, default=0.0)

    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    submissions = relationship("Submission", back_populates="problem")

    __table_args__ = (
        Index('idx_problem_topic_difficulty', 'topic', 'difficulty'),
        Index('idx_problem_ai_generated', 'is_ai_generated'),
    )

class Submission(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    problem_id = Column(Integer, ForeignKey("problems.id", ondelete="CASCADE"), nullable=False, index=True)

    code = Column(Text, nullable=True)
    language = Column(Enum(CodeLanguage), default=CodeLanguage.PYTHON)

    answer_type = Column(String(20), default="code")  # mcq | fill_in | code
    selected_answer = Column(Text, nullable=True)      # chosen MCQ option or fill-in value
    manual_steps = Column(Text, nullable=True)          # user's handwritten solution steps
    ai_step_score = Column(Float, nullable=True)        # 0-100, AI grading of manual_steps
    ai_step_feedback = Column(Text, nullable=True)       # AI feedback on manual_steps

    is_correct = Column(Boolean, nullable=False)
    score = Column(Float, default=0.0)  # 0-100
    execution_time_ms = Column(Integer, nullable=True)

    # Error analysis
    error_type = Column(String(50), nullable=True)  # calculation | conceptual | syntax | timeout
    error_message = Column(Text, nullable=True)

    hints_used = Column(Integer, default=0)
    time_spent_seconds = Column(Integer, nullable=True)

    submitted_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="submissions")
    problem = relationship("Problem", back_populates="submissions")

    __table_args__ = (
        Index('idx_submission_user_problem', 'user_id', 'problem_id'),
        Index('idx_submission_date', 'submitted_at'),
    )

class UserProgress(Base):
    __tablename__ = "user_progress"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    topic = Column(String(100), nullable=False)

    problems_solved = Column(Integer, default=0)
    problems_attempted = Column(Integer, default=0)
    avg_score = Column(Float, default=0.0)
    current_level = Column(Integer, default=1)  # 1-10

    last_practiced = Column(DateTime(timezone=True), nullable=True)
    next_review = Column(DateTime(timezone=True), nullable=True)  # Spaced repetition

    user = relationship("User", back_populates="progress")

    __table_args__ = (
        Index('idx_progress_user_topic', 'user_id', 'topic', unique=True),
    )

class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True)
    name_ar = Column(String(200), nullable=False)
    name_en = Column(String(200), nullable=False)
    description_ar = Column(Text, nullable=False)
    description_en = Column(Text, nullable=False)
    icon = Column(String(100), nullable=False)
    condition_type = Column(String(100), nullable=False)  # streak | solve_count | topic_master | etc
    condition_value = Column(Integer, nullable=False)

class UserAchievement(Base):
    __tablename__ = "user_achievements"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    achievement_id = Column(Integer, ForeignKey("achievements.id", ondelete="CASCADE"), nullable=False)
    earned_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    user = relationship("User", back_populates="achievements")

class DailyChallenge(Base):
    __tablename__ = "daily_challenges"

    id = Column(Integer, primary_key=True)
    date = Column(DateTime(timezone=True), nullable=False, index=True)
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable=False)
    difficulty_override = Column(Enum(Difficulty), nullable=True)

    __table_args__ = (
        Index('idx_daily_date', 'date'),
    )


# ============== DATABASE ENGINE ==============
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
