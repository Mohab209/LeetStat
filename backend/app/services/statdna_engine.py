import math
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta, timezone
from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.database import User, StatDNA, Submission, Problem, UserProgress


class StatDNAEngine:
    """
    محرك حساب وتحديث ملف المستخدم الإحصائي (StatDNA)

    Algorithm:
    1. Topic Score = Accuracy × MasteryFactor × ConsistencyFactor
    2. MasteryFactor = Sigmoid(streak) - rewards sustained performance
    3. ConsistencyFactor = penalizes repeated failures
    4. Phase transitions based on total attempts and score distribution
    """

    # Topic weights for overall proficiency calculation
    TOPIC_WEIGHTS = {
        "descriptive_stats": 1.0,
        "probability": 1.2,
        "distributions": 1.3,
        "hypothesis_testing": 1.5,
        "regression": 1.4,
        "anova": 1.3,
        "experimental_design": 1.1,
        "bayesian": 1.6,
        "time_series": 1.4
    }

    # Phase thresholds
    COLD_START_THRESHOLD = 15
    ADAPTIVE_THRESHOLD = 50

    # Score thresholds
    WEAK_THRESHOLD = 60.0
    STRONG_THRESHOLD = 80.0

    # Decay factor for old attempts (spaced repetition)
    DECAY_DAYS = 30
    DECAY_FACTOR = 0.95

    async def calculate_dna(self, db: AsyncSession, user_id: int) -> StatDNA:
        """إعادة حساب DNA كامل للمستخدم"""

        # Get or create DNA
        result = await db.execute(
            select(StatDNA).where(StatDNA.user_id == user_id)
        )
        dna = result.scalar_one_or_none()

        if not dna:
            dna = StatDNA(
                user_id=user_id,
                total_solved=0,
                total_attempts=0,
                current_streak=0,
                max_streak=0,
                total_time_spent_seconds=0,
                avg_time_per_problem_seconds=0.0,
                weak_topics=[],
                strong_topics=[]
            )
            db.add(dna)

        # Fetch all submissions with problem data
        submissions_result = await db.execute(
            select(Submission, Problem)
            .join(Problem, Submission.problem_id == Problem.id)
            .where(Submission.user_id == user_id)
            .order_by(Submission.submitted_at)
        )
        submissions = submissions_result.all()

        if not submissions:
            return dna

        # Group by topic
        topic_data = defaultdict(lambda: {
            "correct": 0, "total": 0, "streak": 0, "max_streak": 0,
            "recent_correct": 0, "recent_total": 0,
            "total_time": 0, "attempts": []
        })

        for sub, prob in submissions:
            topic = prob.topic
            td = topic_data[topic]

            td["total"] += 1
            td["attempts"].append({
                "correct": sub.is_correct,
                "time": sub.time_spent_seconds or 0,
                "date": sub.submitted_at,
                "score": sub.score
            })

            if sub.is_correct:
                td["correct"] += 1
                td["streak"] += 1
                td["max_streak"] = max(td["max_streak"], td["streak"])
            else:
                td["streak"] = 0

            # Recent performance (last 30 days)
            if sub.submitted_at and (datetime.now(timezone.utc) - sub.submitted_at).days <= 30:
                td["recent_total"] += 1
                if sub.is_correct:
                    td["recent_correct"] += 1

            td["total_time"] += sub.time_spent_seconds or 0

        # Calculate scores
        new_scores = {}
        for topic, td in topic_data.items():
            score = self._calculate_topic_score(td)
            new_scores[topic] = round(score, 1)

        # Fill missing topics with 0
        for topic in self.TOPIC_WEIGHTS.keys():
            if topic not in new_scores:
                new_scores[topic] = 0.0

        # Update DNA
        dna.topic_scores = new_scores
        dna.weak_topics = [t for t, s in new_scores.items() if 0 < s < self.WEAK_THRESHOLD]
        dna.strong_topics = [t for t, s in new_scores.items() if s >= self.STRONG_THRESHOLD]

        # Overall stats
        total_correct = sum(s["correct"] for s in topic_data.values())
        total_attempts = sum(s["total"] for s in topic_data.values())
        dna.total_solved = total_correct
        dna.total_attempts = total_attempts

        # Time metrics
        total_time = sum(s["total_time"] for s in topic_data.values())
        dna.total_time_spent_seconds = total_time
        dna.avg_time_per_problem_seconds = round(total_time / total_attempts, 1) if total_attempts > 0 else 0.0

        # Streak
        dna.current_streak = await self._calculate_streak(db, user_id)
        dna.max_streak = max(dna.max_streak, dna.current_streak)

        # Phase
        if total_attempts < self.COLD_START_THRESHOLD:
            dna.phase = "cold_start"
        elif total_attempts < self.ADAPTIVE_THRESHOLD:
            dna.phase = "adaptive"
        else:
            dna.phase = "advanced"

        dna.last_calculated_at = datetime.now(timezone.utc)
        dna.last_activity_at = datetime.now(timezone.utc)

        await db.commit()

        # Update UserProgress for each topic
        await self._update_topic_progress(db, user_id, topic_data)

        return dna

    def _calculate_topic_score(self, topic_data: Dict) -> float:
        """حساب score لموضوع واحد"""
        total = topic_data["total"]
        correct = topic_data["correct"]

        if total == 0:
            return 0.0

        # Base accuracy
        accuracy = correct / total

        # Mastery Factor: Sigmoid function for streak bonus
        max_streak = topic_data["max_streak"]
        mastery = 1 / (1 + math.exp(-0.4 * (max_streak - 3)))

        # Consistency Factor: penalize repeated failures
        failures = total - correct
        consistency = max(0.5, 1 - (failures * 0.03))

        # Recent performance boost
        recent_total = topic_data["recent_total"]
        if recent_total > 0:
            recent_accuracy = topic_data["recent_correct"] / recent_total
            recent_boost = 0.8 + 0.2 * recent_accuracy
        else:
            recent_boost = 1.0

        # Time efficiency bonus (faster = better, but not too fast)
        avg_time = topic_data["total_time"] / total if total > 0 else 0
        if avg_time > 0:
            # Optimal time: 3-10 minutes per problem
            time_efficiency = min(1.0, max(0.8, 1 - abs(avg_time - 300) / 600))
        else:
            time_efficiency = 1.0

        score = accuracy * 100 * (0.5 + 0.2 * mastery + 0.1 * consistency + 0.1 * recent_boost + 0.1 * time_efficiency)
        return min(100.0, max(0.0, score))

    async def _calculate_streak(self, db: AsyncSession, user_id: int) -> int:
        """حساب الـ streak الحالي"""
        result = await db.execute(
            select(Submission.submitted_at)
            .where(Submission.user_id == user_id, Submission.is_correct == True)
            .order_by(Submission.submitted_at.desc())
        )
        dates = result.scalars().all()

        if not dates:
            return 0

        streak = 0
        today = datetime.now(timezone.utc).date()
        check_date = today

        for sub_date in dates:
            sub_day = sub_date.date()
            if sub_day == check_date:
                streak += 1
                check_date = sub_day - timedelta(days=1)
            elif sub_day < check_date:
                break

        return streak

    async def _update_topic_progress(self, db: AsyncSession, user_id: int, topic_data: Dict):
        """تحديث تقدم المستخدم في كل موضوع"""
        for topic, td in topic_data.items():
            result = await db.execute(
                select(UserProgress).where(
                    and_(UserProgress.user_id == user_id, UserProgress.topic == topic)
                )
            )
            progress = result.scalar_one_or_none()

            if not progress:
                progress = UserProgress(user_id=user_id, topic=topic)
                db.add(progress)

            progress.problems_solved = td["correct"]
            progress.problems_attempted = td["total"]
            progress.avg_score = round(sum(a["score"] for a in td["attempts"]) / len(td["attempts"]), 1) if td["attempts"] else 0
            progress.last_practiced = datetime.now(timezone.utc)

            # Spaced repetition: next review
            accuracy = td["correct"] / td["total"] if td["total"] > 0 else 0
            if accuracy >= 0.9:
                days_until_review = 14
            elif accuracy >= 0.7:
                days_until_review = 7
            elif accuracy >= 0.5:
                days_until_review = 3
            else:
                days_until_review = 1

            progress.next_review = datetime.now(timezone.utc) + timedelta(days=days_until_review)

            # Level up logic
            level_thresholds = [5, 15, 30, 50, 75, 100, 130, 165, 200]  # Problems solved per level
            for i, threshold in enumerate(level_thresholds, 1):
                if td["correct"] >= threshold:
                    progress.current_level = i + 1

        await db.commit()

    def get_dna_summary(self, dna: StatDNA) -> Dict:
        """ملخص DNA للعرض في Frontend"""

        # Calculate overall proficiency
        scores = dna.topic_scores or {}
        weighted_sum = sum(
            scores.get(t, 0) * w 
            for t, w in self.TOPIC_WEIGHTS.items()
        )
        total_weight = sum(self.TOPIC_WEIGHTS.values())
        overall_proficiency = round(weighted_sum / total_weight, 1) if total_weight > 0 else 0

        # Rank
        rank = self._calculate_rank(overall_proficiency)

        return {
            "phase": dna.phase,
            "phase_label": {
                "cold_start": "🧪 Discovery",
                "adaptive": "🎯 Adaptive",
                "advanced": "🏆 Advanced"
            }.get(dna.phase, dna.phase),
            "topic_scores": scores,
            "weak_topics": dna.weak_topics or [],
            "strong_topics": dna.strong_topics or [],
            "overall_proficiency": overall_proficiency,
            "rank": rank,
            "total_solved": dna.total_solved,
            "total_attempts": dna.total_attempts,
            "accuracy": round(dna.total_solved / dna.total_attempts * 100, 1) if dna.total_attempts > 0 else 0,
            "current_streak": dna.current_streak,
            "max_streak": dna.max_streak,
            "total_time_hours": round(dna.total_time_spent_seconds / 3600, 1),
            "avg_time_minutes": round(dna.avg_time_per_problem_seconds / 60, 1),
            "recommendations": self._generate_recommendations(dna),
            "next_milestones": self._get_next_milestones(dna)
        }

    def _calculate_rank(self, proficiency: float) -> str:
        """حساب رتبة المستخدم"""
        if proficiency >= 95:
            return "Grandmaster 🏆"
        elif proficiency >= 85:
            return "Master ⭐"
        elif proficiency >= 75:
            return "Expert 💎"
        elif proficiency >= 60:
            return "Advanced 🥈"
        elif proficiency >= 40:
            return "Intermediate 🥉"
        elif proficiency >= 20:
            return "Beginner 📚"
        else:
            return "Novice 🌱"

    def _generate_recommendations(self, dna: StatDNA) -> List[Dict]:
        """توليد توصيات مخصصة"""
        recs = []

        if dna.phase == "cold_start":
            recs.append({
                "type": "info",
                "message": "Keep solving diverse problems to discover your strengths and weaknesses",
                "action": "Solve 5 more problems to unlock your StatDNA"
            })
            return recs

        # Weak topics focus
        if dna.weak_topics:
            recs.append({
                "type": "focus",
                "message": f"Focus on: {', '.join(dna.weak_topics[:3])}",
                "action": "Start weak topic practice",
                "priority": "high"
            })

        # Streak motivation
        if dna.current_streak >= 7:
            recs.append({
                "type": "achievement",
                "message": f"🔥 {dna.current_streak}-day streak! Try harder problems",
                "action": "Challenge yourself",
                "priority": "medium"
            })
        elif dna.current_streak == 0 and dna.total_attempts > 10:
            recs.append({
                "type": "warning",
                "message": "Comeback time! Start with an easy problem",
                "action": "Warm up",
                "priority": "high"
            })

        # Spaced repetition
        if dna.strong_topics and len(dna.strong_topics) >= 2:
            recs.append({
                "type": "review",
                "message": f"Review {dna.strong_topics[0]} to maintain mastery",
                "action": "Quick review",
                "priority": "low"
            })

        # Time-based recommendation
        if dna.avg_time_per_problem_seconds > 600:  # > 10 min
            recs.append({
                "type": "tip",
                "message": "You're spending a lot of time per problem. Try timed practice!",
                "action": "Speed run",
                "priority": "medium"
            })

        return recs

    def _get_next_milestones(self, dna: StatDNA) -> List[Dict]:
        """الإنجازات القادمة"""
        milestones = []

        # Streak milestones
        streak_targets = [3, 7, 14, 30, 100]
        for target in streak_targets:
            if dna.current_streak < target:
                milestones.append({
                    "type": "streak",
                    "target": target,
                    "current": dna.current_streak,
                    "label": f"{target}-day streak",
                    "progress": round(dna.current_streak / target * 100, 1)
                })
                break

        # Solve count milestones
        solve_targets = [10, 25, 50, 100, 250, 500]
        for target in solve_targets:
            if dna.total_solved < target:
                milestones.append({
                    "type": "solves",
                    "target": target,
                    "current": dna.total_solved,
                    "label": f"{target} problems solved",
                    "progress": round(dna.total_solved / target * 100, 1)
                })
                break

        # Topic mastery milestones
        for topic, score in (dna.topic_scores or {}).items():
            if score < 90:
                milestones.append({
                    "type": "mastery",
                    "target": 90,
                    "current": score,
                    "label": f"Master {topic}",
                    "progress": round(score / 90 * 100, 1)
                })
                break

        return milestones[:3]


statdna_engine = StatDNAEngine()