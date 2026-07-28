import json
import re
from typing import Dict, Any, List

from app.services.ai_generator import ai_generator


class StepEvaluator:
    """
    يقيّم خطوات الحل اليدوية اللي بيكتبها اليوزر، بمقارنتها بالخطوات
    الصحيحة المخزنة مع المسألة، ويرجّع درجة (0-100) وفيدباك نصي.
    """

    async def evaluate(
        self,
        question: str,
        correct_steps: List[str],
        correct_answer: str,
        user_steps: str,
        language: str = "ar",
    ) -> Dict[str, Any]:
        if not user_steps or not user_steps.strip():
            return {
                "score": 0.0,
                "feedback": "لم تكتب أي خطوات حل." if language == "ar" else "No solution steps were written.",
            }

        steps_joined = "\n".join(f"- {s}" for s in (correct_steps or []))
        lang_name = "العربية" if language == "ar" else "الإنجليزية"

        prompt = f"""أنت مُصحّح إحصاء خبير. قيّم خطوات حل الطالب مقارنة بالحل الصحيح.

## السؤال:
{question}

## الحل الصحيح (خطوات مرجعية):
{steps_joined}

## الإجابة النهائية الصحيحة:
{correct_answer}

## خطوات الطالب (كما كتبها بنفسه):
{user_steps}

## المطلوب:
قيّم مدى صحة ومنطقية خطوات الطالب (مش بس الإجابة النهائية)، وارجع فيدباك بناء باللغة {lang_name}.

أرجع JSON فقط بهذا الشكل بالضبط، بدون أي نص خارج الـ JSON:
{{
    "score": 85,
    "feedback": "فيدباك قصير وبنّاء (2-3 جمل) يوضح إيه اللي صح وإيه اللي محتاج تحسين"
}}"""

        providers_order = ["groq", "cerebras", "openrouter"]
        last_error = None

        for provider_name in providers_order:
            try:
                provider = ai_generator.providers[provider_name]
                raw = await provider.generate(prompt, temperature=0.3)
                return self._parse(raw)
            except Exception as e:
                last_error = e
                continue

        # All providers failed — fail open with a neutral score rather than
        # blocking the user's submission entirely.
        return {
            "score": 50.0,
            "feedback": (
                "تعذّر تقييم الخطوات آليًا حاليًا، تم احتساب نصف الدرجة مؤقتًا."
                if language == "ar"
                else "Could not auto-grade the steps right now; a neutral score was applied."
            ),
        }

    def _parse(self, raw: str) -> Dict[str, Any]:
        cleaned = raw.strip()
        cleaned = re.sub(r'^```json\s*', '', cleaned)
        cleaned = re.sub(r'^```\s*', '', cleaned)
        cleaned = re.sub(r'```\s*$', '', cleaned)
        cleaned = cleaned.strip()

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r'\{.*\}', cleaned, re.DOTALL)
            if not match:
                raise ValueError(f"No JSON in step-evaluation response: {raw[:300]}")
            data = json.loads(match.group())

        score = float(data.get("score", 0))
        score = max(0.0, min(100.0, score))
        feedback = str(data.get("feedback", "")).strip()

        return {"score": score, "feedback": feedback}


step_evaluator = StepEvaluator()
