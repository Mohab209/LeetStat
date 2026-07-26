import random
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_

from app.models.database import (
    Problem, Submission, StatDNA, UserProgress, 
    User, Difficulty, UserPhase
)
from app.services.ai_generator import ai_generator


class ProblemRecommender:
    """
    خوارزمية توصية المسائل الذكية

    Cold Start (0-15 attempts):
        - 100% curated problems, evenly distributed across topics
        - Random difficulty within easy-medium

    Adaptive (15-50 attempts):
        - 60% weak topics (focus on improvement)
        - 25% strong topics (maintenance)
        - 15% unexplored topics (discovery)

    Advanced (50+ attempts):
        - 40% AI-generated custom problems
        - 30% cross-topic challenges
        - 20% strong topic maintenance (hard)
        - 10% new topic exploration
    """

    # Topic distribution for cold start
    COLD_START_DISTRIBUTION = {
        "descriptive_stats": 0.25,
        "probability": 0.20,
        "distributions": 0.20,
        "hypothesis_testing": 0.15,
        "regression": 0.10,
        "anova": 0.05,
        "experimental_design": 0.05
    }

    ADAPTIVE_RATIOS = {
        "weak_focus": 0.60,
        "strong_maintenance": 0.25,
        "exploration": 0.15
    }

    ADVANCED_RATIOS = {
        "ai_generated": 0.40,
        "cross_topic": 0.30,
        "strong_maintenance": 0.20,
        "exploration": 0.10
    }

    ALL_TOPICS = list(COLD_START_DISTRIBUTION.keys())

    async def get_next_problems(
        self,
        db: AsyncSession,
        user_id: int,
        count: int = 5
    ) -> List[Dict]:
        """الحصول على المسائل المقترحة"""

        # Get user DNA
        dna_result = await db.execute(
            select(StatDNA).where(StatDNA.user_id == user_id)
        )
        dna = dna_result.scalar_one_or_none()

        if not dna or dna.phase == UserPhase.COLD_START:
            return await self._cold_start_recommendation(db, user_id, count)

        if dna.phase == UserPhase.ADAPTIVE:
            return await self._adaptive_recommendation(db, dna, user_id, count)

        return await self._advanced_recommendation(db, dna, user_id, count)

    async def _cold_start_recommendation(
        self,
        db: AsyncSession,
        user_id: int,
        count: int
    ) -> List[Dict]:
        """مرحلة الاكتشاف - مسائل متنوعة وعشوائية"""
        problems = []

        # Get already solved problems
        solved_result = await db.execute(
            select(Submission.problem_id)
            .where(Submission.user_id == user_id)
        )
        solved_ids = {r[0] for r in solved_result.all()}

        # Distribute by topic
        for topic, ratio in self.COLD_START_DISTRIBUTION.items():
            n = max(1, round(count * ratio))

            result = await db.execute(
                select(Problem)
                .where(
                    Problem.topic == topic,
                    Problem.difficulty.in_([Difficulty.EASY, Difficulty.MEDIUM]),
                    Problem.id.notin_(solved_ids) if solved_ids else True
                )
                .order_by(func.random())
                .limit(n)
            )
            topic_problems = result.scalars().all()
            problems.extend(topic_problems)

        # Shuffle and deduplicate
        random.shuffle(problems)
        seen_ids = set()
        unique_problems = []
        for p in problems:
            if p.id not in seen_ids:
                seen_ids.add(p.id)
                unique_problems.append(p)

        return self._format_problems(unique_problems[:count])

    async def _adaptive_recommendation(
        self,
        db: AsyncSession,
        dna: StatDNA,
        user_id: int,
        count: int
    ) -> List[Dict]:
        """مرحلة التكيف - تركيز على الضعف"""
        problems = []

        # Get solved problems
        solved_result = await db.execute(
            select(Submission.problem_id)
            .where(Submission.user_id == user_id)
        )
        solved_ids = {r[0] for r in solved_result.all()}

        # 1. Weak topics focus (60%)
        weak_count = max(1, round(count * self.ADAPTIVE_RATIOS["weak_focus"]))
        if dna.weak_topics:
            for topic in dna.weak_topics[:3]:
                n = max(1, weak_count // len(dna.weak_topics))

                # Determine difficulty based on score
                score = dna.topic_scores.get(topic, 0)
                if score < 30:
                    target_diff = [Difficulty.EASY]
                elif score < 50:
                    target_diff = [Difficulty.EASY, Difficulty.MEDIUM]
                else:
                    target_diff = [Difficulty.MEDIUM]

                result = await db.execute(
                    select(Problem)
                    .where(
                        Problem.topic == topic,
                        Problem.difficulty.in_(target_diff),
                        Problem.id.notin_(solved_ids) if solved_ids else True
                    )
                    .order_by(func.random())
                    .limit(n)
                )
                problems.extend(result.scalars().all())

        # 2. Strong topics maintenance (25%)
        strong_count = max(1, round(count * self.ADAPTIVE_RATIOS["strong_maintenance"]))
        if dna.strong_topics:
            for topic in dna.strong_topics[:2]:
                n = max(1, strong_count // len(dna.strong_topics))

                result = await db.execute(
                    select(Problem)
                    .where(
                        Problem.topic == topic,
                        Problem.difficulty.in_([Difficulty.MEDIUM, Difficulty.HARD]),
                        Problem.id.notin_(solved_ids) if solved_ids else True
                    )
                    .order_by(func.random())
                    .limit(n)
                )
                problems.extend(result.scalars().all())

        # 3. Exploration (15%)
        explore_count = count - len(problems)
        if explore_count > 0:
            practiced = set(dna.topic_scores.keys()) if dna.topic_scores else set()
            unexplored = [t for t in self.ALL_TOPICS if t not in practiced or dna.topic_scores.get(t, 0) == 0]

            if unexplored:
                result = await db.execute(
                    select(Problem)
                    .where(
                        Problem.topic.in_(unexplored),
                        Problem.difficulty == Difficulty.EASY,
                        Problem.id.notin_(solved_ids) if solved_ids else True
                    )
                    .order_by(func.random())
                    .limit(explore_count)
                )
                problems.extend(result.scalars().all())

        # Fill remaining
        if len(problems) < count:
            remaining = count - len(problems)
            result = await db.execute(
                select(Problem)
                .where(Problem.id.notin_(solved_ids) if solved_ids else True)
                .order_by(func.random())
                .limit(remaining)
            )
            problems.extend(result.scalars().all())

        random.shuffle(problems)
        return self._format_problems(problems[:count])

    async def _advanced_recommendation(
        self,
        db: AsyncSession,
        dna: StatDNA,
        user_id: int,
        count: int
    ) -> List[Dict]:
        """مرحلة المتقدمين - تحديات + AI"""
        problems = []

        # Get solved problems
        solved_result = await db.execute(
            select(Submission.problem_id)
            .where(Submission.user_id == user_id)
        )
        solved_ids = {r[0] for r in solved_result.all()}

        # 1. AI-generated custom problems (40%)
        ai_count = max(1, round(count * self.ADVANCED_RATIOS["ai_generated"]))
        for _ in range(ai_count):
            if dna.weak_topics:
                topic = random.choice(dna.weak_topics)
            else:
                topic = random.choice(self.ALL_TOPICS)

            score = dna.topic_scores.get(topic, 0)
            difficulty = Difficulty.HARD if score > 70 else Difficulty.MEDIUM

            try:
                generated = await ai_generator.generate_problem(
                    topic=topic,
                    difficulty=difficulty.value,
                    language="ar",
                    user_dna={
                        "weak_topics": dna.weak_topics or [],
                        "strong_topics": dna.strong_topics or [],
                        "topic_scores": dna.topic_scores or {}
                    }
                )

                # Validate
                is_valid = await ai_generator.validate_problem(generated)
                if is_valid:
                    # Save to DB
                    problem = Problem(
                        title_ar=generated["title"],
                        title_en=generated["title_en"],
                        description_ar=generated["description"],
                        description_en=generated["description_en"],
                        difficulty=difficulty,
                        topic=generated["topic"],
                        subtopic=generated.get("subtopic"),
                        tags=generated.get("tags", []),
                        is_ai_generated=True,
                        ai_model_used=generated.get("ai_model_used"),
                        dataset=generated.get("dataset"),
                        question=generated["question"],
                        options=generated.get("options"),
                        correct_answer=generated.get("correct_answer"),
                        hint=generated.get("hint"),
                        solution_steps=generated.get("solution_steps", []),
                        expected_value=generated.get("expected_value"),
                        validation_code=generated.get("validation_code", "")
                    )
                    db.add(problem)
                    await db.commit()
                    await db.refresh(problem)
                    problems.append(problem)

            except Exception as e:
                # Fallback to existing problem
                result = await db.execute(
                    select(Problem)
                    .where(
                        Problem.topic == topic,
                        Problem.difficulty == difficulty,
                        Problem.id.notin_(solved_ids) if solved_ids else True
                    )
                    .order_by(func.random())
                    .limit(1)
                )
                p = result.scalar_one_or_none()
                if p:
                    problems.append(p)

        # 2. Cross-topic challenges (30%)
        cross_count = max(1, round(count * self.ADVANCED_RATIOS["cross_topic"]))
        weak_tags = dna.weak_topics[:2] if dna.weak_topics else ["probability", "regression"]

        result = await db.execute(
            select(Problem)
            .where(
                Problem.difficulty == Difficulty.HARD,
                Problem.tags.overlap(weak_tags),
                Problem.id.notin_(solved_ids) if solved_ids else True
            )
            .order_by(func.random())
            .limit(cross_count)
        )
        problems.extend(result.scalars().all())

        # 3. Strong topic maintenance (20%)
        review_count = max(1, round(count * self.ADVANCED_RATIOS["strong_maintenance"]))
        if dna.strong_topics:
            result = await db.execute(
                select(Problem)
                .where(
                    Problem.topic.in_(dna.strong_topics),
                    Problem.difficulty == Difficulty.HARD,
                    Problem.id.notin_(solved_ids) if solved_ids else True
                )
                .order_by(func.random())
                .limit(review_count)
            )
            problems.extend(result.scalars().all())

        # 4. Exploration (10%)
        explore_count = count - len(problems)
        if explore_count > 0:
            result = await db.execute(
                select(Problem)
                .where(Problem.id.notin_(solved_ids) if solved_ids else True)
                .order_by(func.random())
                .limit(explore_count)
            )
            problems.extend(result.scalars().all())

        random.shuffle(problems)
        return self._format_problems(problems[:count])

    async def get_daily_challenge(
        self,
        db: AsyncSession,
        user_id: int
    ) -> Optional[Dict]:
        """التحدي اليومي المخصص"""

        dna_result = await db.execute(
            select(StatDNA).where(StatDNA.user_id == user_id)
        )
        dna = dna_result.scalar_one_or_none()

        if not dna:
            # Random medium problem for new users
            result = await db.execute(
                select(Problem)
                .where(Problem.difficulty == Difficulty.MEDIUM)
                .order_by(func.random())
                .limit(1)
            )
            problem = result.scalar_one_or_none()
            return self._format_problem(problem) if problem else None

        # Target weakest topic
        if dna.weak_topics:
            target_topic = dna.weak_topics[0]
            score = dna.topic_scores.get(target_topic, 0)
            target_diff = Difficulty.HARD if score > 40 else Difficulty.MEDIUM
        else:
            target_topic = random.choice(self.ALL_TOPICS)
            target_diff = Difficulty.HARD

        result = await db.execute(
            select(Problem)
            .where(
                Problem.topic == target_topic,
                Problem.difficulty == target_diff
            )
            .order_by(func.random())
            .limit(1)
        )
        problem = result.scalar_one_or_none()

        if not problem:
            # Fallback
            result = await db.execute(
                select(Problem)
                .where(Problem.difficulty == Difficulty.HARD)
                .order_by(func.random())
                .limit(1)
            )
            problem = result.scalar_one_or_none()

        return self._format_problem(problem) if problem else None

    def _format_problems(self, problems: List[Problem]) -> List[Dict]:
        """تنسيق المسائل للـ response"""
        return [self._format_problem(p) for p in problems if p]

    def _format_problem(self, problem: Problem) -> Dict:
        """تنسيق مسألة واحدة"""
        if not problem:
            return None
        return {
            "id": problem.id,
            "title": problem.title_ar,
            "title_en": problem.title_en,
            "difficulty": problem.difficulty.value,
            "topic": problem.topic,
            "subtopic": problem.subtopic,
            "tags": problem.tags or [],
            "is_ai_generated": problem.is_ai_generated,
            "solve_count": problem.solve_count,
            "attempt_count": problem.attempt_count,
            "avg_score": problem.avg_score
        }


recommender = ProblemRecommender()
