import json
import asyncio
import re
from typing import Optional, Dict, Any, List
import httpx
from datetime import datetime, timedelta

from app.config import get_settings
from app.models.database import Problem

settings = get_settings()


class AIProvider:
    """Base class for AI providers"""

    async def generate(self, prompt: str, **kwargs) -> str:
        raise NotImplementedError


class GroqProvider(AIProvider):
    """Groq API - Primary provider (fastest)"""

    def __init__(self):
        self.client = httpx.AsyncClient(
            base_url=settings.GROQ_BASE_URL,
            headers={
                "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            timeout=30.0,
            limits=httpx.Limits(max_connections=50, max_keepalive_connections=20)
        )

    async def generate(self, prompt: str, model: Optional[str] = None, temperature: float = 0.7) -> str:
        model = model or settings.GROQ_MODEL_QUALITY

        response = await self.client.post("/chat/completions", json={
            "model": model,
            "messages": [
                {"role": "system", "content": "You are an expert statistics problem generator. Always respond with valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            "temperature": temperature,
            "max_tokens": 2500,
            "response_format": {"type": "json_object"}
        })

        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    async def close(self):
        await self.client.aclose()


class CerebrasProvider(AIProvider):
    """Cerebras API - Batch provider (1M tokens/day free)"""

    def __init__(self):
        self.client = httpx.AsyncClient(
            base_url=settings.CEREBRAS_BASE_URL,
            headers={
                "Authorization": f"Bearer {settings.CEREBRAS_API_KEY}",
                "Content-Type": "application/json"
            },
            timeout=60.0
        )

    async def generate(self, prompt: str, **kwargs) -> str:
        response = await self.client.post("/chat/completions", json={
            "model": "llama-3.3-70b",
            "messages": [
                {"role": "system", "content": "You are an expert statistics problem generator. Always respond with valid JSON only."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 2500
        })

        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    async def close(self):
        await self.client.aclose()


class OpenRouterProvider(AIProvider):
    """OpenRouter - Failover provider (20+ free models)"""

    FREE_MODELS = [
        "meta-llama/llama-3.3-70b-instruct:free",
        "meta-llama/llama-3.1-8b-instruct:free",
        "google/gemini-2.0-flash-exp:free",
        "nvidia/llama-3.1-nemotron-70b-instruct:free"
    ]

    def __init__(self):
        self.client = httpx.AsyncClient(
            base_url=settings.OPENROUTER_BASE_URL,
            headers={
                "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": settings.FRONTEND_URL,
                "X-Title": "LeetStat"
            },
            timeout=45.0
        )

    async def generate(self, prompt: str, **kwargs) -> str:
        # Try each free model in order
        for model in self.FREE_MODELS:
            try:
                response = await self.client.post("/chat/completions", json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": "You are an expert statistics problem generator. Always respond with valid JSON only."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 2500
                })

                response.raise_for_status()
                data = response.json()

                if "choices" in data and len(data["choices"]) > 0:
                    return data["choices"][0]["message"]["content"]

            except Exception as e:
                continue

        raise Exception("All OpenRouter free models failed")

    async def close(self):
        await self.client.aclose()


class AIGenerator:
    """
    مولد المسائل الإحصائية باستخدام Free AI APIs
    Strategy: Groq primary → Cerebras batch → OpenRouter failover
    """

    TOPIC_NAMES_AR = {
        "descriptive_stats": "الإحصاء الوصفي",
        "probability": "الاحتمالات",
        "distributions": "التوزيعات الاحتمالية",
        "hypothesis_testing": "اختبارات الفرضيات",
        "regression": "الانحدار والارتباط",
        "anova": "تحليل التباين ANOVA",
        "experimental_design": "التصميم التجريبي",
        "bayesian": "الإحصاء البايزي",
        "time_series": "السلاسل الزمنية"
    }

    DIFFICULTY_DESC = {
        "easy": {
            "ar": "سهل - خطوة واحدة، بيانات بسيطة (n<30)، صيغة مباشرة",
            "en": "Easy - single step, simple data (n<30), direct formula"
        },
        "medium": {
            "ar": "متوسط - 2-3 خطوات، بيانات واقعية (n=50-200)، يتطلب تفسيراً",
            "en": "Medium - 2-3 steps, realistic data (n=50-200), requires interpretation"
        },
        "hard": {
            "ar": "صعب - معقد، دمج موضوعين، بيانات كبيرة (n>200)، يتطلب كتابة كود Python",
            "en": "Hard - complex, cross-topic, large data (n>200), requires Python code"
        }
    }

    def __init__(self):
        self.providers = {
            "groq": GroqProvider(),
            "cerebras": CerebrasProvider(),
            "openrouter": OpenRouterProvider()
        }
        self._generation_count = 0
        self._last_reset = datetime.utcnow()

    def _check_rate_limit(self):
        """Check daily generation limit"""
        now = datetime.utcnow()
        if now - self._last_reset > timedelta(days=1):
            self._generation_count = 0
            self._last_reset = now

        if self._generation_count >= settings.AI_GENERATION_DAILY_LIMIT:
            raise Exception("Daily AI generation limit reached")

    async def generate_problem(
        self,
        topic: str,
        difficulty: str,
        language: str = "ar",
        user_dna: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """توليد مسألة إحصائية مخصصة"""
        self._check_rate_limit()

        prompt = self._build_prompt(topic, difficulty, language, user_dna)

        # Strategy: Try providers in order
        providers_order = ["groq", "cerebras", "openrouter"]
        last_error = None

        for provider_name in providers_order:
            try:
                provider = self.providers[provider_name]
                raw_response = await provider.generate(prompt)

                problem_data = self._parse_response(raw_response, topic, difficulty, language)
                problem_data["ai_model_used"] = provider_name

                self._generation_count += 1
                return problem_data

            except Exception as e:
                last_error = e
                continue

        raise Exception(f"All AI providers failed. Last error: {last_error}")

    def _build_prompt(
        self,
        topic: str,
        difficulty: str,
        language: str,
        user_dna: Optional[Dict]
    ) -> str:
        """بناء prompt مهيكل لتوليد مسألة"""

        topic_name = self.TOPIC_NAMES_AR.get(topic, topic)
        diff_desc = self.DIFFICULTY_DESC[difficulty]["ar" if language == "ar" else "en"]

        # DNA context
        dna_context = ""
        if user_dna:
            weak = user_dna.get("weak_topics", [])
            strong = user_dna.get("strong_topics", [])
            scores = user_dna.get("topic_scores", {})

            if weak:
                dna_context += f"\nالمواضيع الضعيفة للمستخدم (يركز عليها): {', '.join(weak)}.\n"
            if strong:
                dna_context += f"المواضيع القوية: {', '.join(strong)}.\n"

            # Add specific score context
            topic_score = scores.get(topic, 0)
            if topic_score > 0:
                dna_context += f"نقطة المستخدم في {topic_name}: {topic_score}/100.\n"

        prompt = f"""أنت مولد مسائل إحصائية متخصص بمستوى عالمي. أنشئ مسألة إحصائية باللغة {'العربية' if language == 'ar' else 'الإنجليزية'}.

## المتطلبات:
- الموضوع: {topic_name}
- الصعوبة: {diff_desc}
{dna_context}

## قواعد صارمة:
1. السيناريو يجب أن يكون واقعياً 100% (طب، أعمال، تعليم، رياضة، بيئة، اقتصاد)
2. Dataset JSON حقيقي ومنطقي (5-15 صف، أعمدة واضحة)
3. المطلوب واضح تماماً وقابل للحل برقم واحد أو كود Python
4. للمسائل السهلة/المتوسطة: 4 خيارات إجابة (MCQ) مع توضيح السبب لكل خيار
5. تلميح واحد خفيف (لا يعطي الإجابة مباشرة)
6. خطوات الحل مفصلة بالترتيب
7. كود Python للتحقق من الإجابة (يجب أن يطبع القيمة النهائية)
8. المسألة يجب أن تكون ثنائية اللغة بالكامل: كل حقل نصي له نسخة عربية ونسخة إنجليزية (question/question_en، hint/hint_en، solution_steps/solution_steps_en)، بغض النظر عن اللغة الأساسية المطلوبة أعلاه

## صيغة الإخراج (JSON فقط، لا تضف أي نص خارج JSON):
{{
    "title": "عنوان جذاب للمسألة",
    "title_en": "English title",
    "description": "نص المسألة الكامل مع السيناريو والبيانات",
    "description_en": "English description",
    "dataset": {{
        "headers": ["عمود1", "عمود2"],
        "rows": [[1, 2], [3, 4]]
    }},
    "question": "السؤال المحدد والواضح",
    "question_en": "The same question in English",
    "options": ["أ) ...", "ب) ...", "ج) ...", "د) ..."],
    "correct_answer": "ب) ...",
    "hint": "تلميح خفيف يوجه للحل",
    "hint_en": "The same hint in English",
    "solution_steps": ["الخطوة 1: ...", "الخطوة 2: ..."],
    "solution_steps_en": ["Step 1: ...", "Step 2: ..."],
    "expected_value": "42.5",
    "validation_code": "import numpy as np\n# كود التحقق\nprint(result)",
    "topic": "{topic}",
    "difficulty": "{difficulty}",
    "tags": ["tag1", "tag2"]
}}"""

        return prompt

    def _parse_response(self, raw: str, topic: str, difficulty: str, language: str) -> Dict[str, Any]:
        """تحليل رد الـ AI"""
        # تنظيف
        cleaned = raw.strip()

        # إزالة markdown code blocks
        cleaned = re.sub(r'^```json\s*', '', cleaned)
        cleaned = re.sub(r'^```\s*', '', cleaned)
        cleaned = re.sub(r'```\s*$', '', cleaned)
        cleaned = cleaned.strip()

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as e:
            # محاولة ثانية: استخراج JSON من النص
            json_match = re.search(r'\{.*\}', cleaned, re.DOTALL)
            if json_match:
                try:
                    data = json.loads(json_match.group())
                except:
                    raise ValueError(f"Invalid JSON from AI: {e}\nRaw: {raw[:500]}")
            else:
                raise ValueError(f"No JSON found in AI response: {raw[:500]}")

        # التحقق من الحقول الإلزامية
        required = ["title", "description", "question", "expected_value", "validation_code"]
        for field in required:
            if field not in data or not data[field]:
                raise ValueError(f"Missing required field: {field}")

        # تعيين defaults
        data.setdefault("title_en", data["title"])
        data.setdefault("description_en", data["description"])
        data.setdefault("question_en", data["question"])
        data.setdefault("options", None)
        data.setdefault("correct_answer", None)
        data.setdefault("hint", "فكر في الصيغة الأساسية للموضوع")
        data.setdefault("hint_en", data.get("hint"))
        data.setdefault("solution_steps", [])
        data.setdefault("solution_steps_en", data.get("solution_steps", []))
        data.setdefault("dataset", None)
        data.setdefault("tags", [topic, difficulty])
        data.setdefault("subtopic", None)

        # Metadata
        data["is_ai_generated"] = True
        data["topic"] = topic
        data["difficulty"] = difficulty
        data["language"] = language

        return data

    async def validate_problem(self, problem_data: Dict) -> bool:
        """التحقق الآمن من صحة المسألة المولدة"""
        import subprocess
        import tempfile
        import os

        code = problem_data.get("validation_code", "")
        if not code:
            return False

        # Wrapper آمن
        wrapped_code = f"""
import sys
sys.setrecursionlimit(100)

{code}

print("\nVALIDATION_PASSED")
"""

        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, dir='/tmp') as f:
                f.write(wrapped_code)
                temp_path = f.name

            # تشغيل مع resource limits
            result = subprocess.run(
                ["python", temp_path],
                capture_output=True,
                text=True,
                timeout=settings.SANDBOX_TIMEOUT_SECONDS,
                cwd="/tmp"
            )

            os.unlink(temp_path)

            if result.returncode != 0:
                return False

            return "VALIDATION_PASSED" in result.stdout

        except subprocess.TimeoutExpired:
            return False
        except Exception as e:
            return False

    async def batch_generate(
        self,
        topics: List[str],
        difficulties: List[str],
        count_per_combo: int = 2
    ) -> List[Dict]:
        """توليد دفعة من المسائل (للـ seeding الليلي)"""
        problems = []

        for topic in topics:
            for difficulty in difficulties:
                for _ in range(count_per_combo):
                    try:
                        problem = await self.generate_problem(topic, difficulty, "ar")
                        if await self.validate_problem(problem):
                            problems.append(problem)
                    except Exception as e:
                        continue

        return problems

    async def close(self):
        for provider in self.providers.values():
            await provider.close()


# Singleton
ai_generator = AIGenerator()
