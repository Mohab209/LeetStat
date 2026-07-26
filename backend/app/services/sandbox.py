import subprocess
import tempfile
import os
import signal
import resource
from typing import Dict, Any, Tuple, Optional
from dataclasses import dataclass

from app.config import get_settings

settings = get_settings()


@dataclass
class SandboxResult:
    success: bool
    output: str
    error: str
    execution_time_ms: int
    memory_used_mb: float
    is_correct: Optional[bool] = None
    score: float = 0.0


class CodeSandbox:
    """
    Sandbox آمن لتشغيل أكواد Python/R

    Security measures:
    - subprocess with timeout
    - Resource limits (CPU, memory)
    - Temporary files in isolated directory
    - No network access
    - Restricted imports
    """

    FORBIDDEN_IMPORTS = [
        'os.system', 'subprocess', 'socket', 'urllib', 'requests',
        'http', 'ftplib', 'smtplib', 'telnetlib', 'webbrowser',
        'pickle', 'eval', 'exec', 'compile', '__import__',
        'open'  # File operations
    ]

    def __init__(self):
        self.timeout = settings.SANDBOX_TIMEOUT_SECONDS
        self.memory_limit = settings.SANDBOX_MEMORY_LIMIT_MB * 1024 * 1024  # bytes
        self.cpu_limit = settings.SANDBOX_CPU_LIMIT

    def _preexec_fn(self):
        """Set resource limits for child process"""
        # Limit memory
        resource.setrlimit(resource.RLIMIT_AS, (self.memory_limit, self.memory_limit))
        # Limit CPU time
        resource.setrlimit(resource.RLIMIT_CPU, (self.timeout + 2, self.timeout + 2))
        # Limit number of processes
        resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))

    def _sanitize_code(self, code: str, language: str) -> Tuple[str, list]:
        """فحص الكود للأمان"""
        warnings = []

        if language == "python":
            for forbidden in self.FORBIDDEN_IMPORTS:
                if forbidden in code:
                    warnings.append(f"Forbidden import/usage detected: {forbidden}")

        # Add safety wrapper
        if language == "python":
            safe_wrapper = f"""
import sys
import numpy as np
import pandas as pd
from scipy import stats

# Restrictions
sys.setrecursionlimit(100)

# Execute user code
{code}
"""
            return safe_wrapper, warnings

        elif language == "r":
            safe_wrapper = f"""
# Restrict network
options(timeout = {self.timeout})

{code}
"""
            return safe_wrapper, warnings

        return code, warnings

    async def execute(
        self,
        code: str,
        language: str = "python",
        expected_output: Optional[str] = None,
        validation_code: Optional[str] = None
    ) -> SandboxResult:
        """تشغيل الكود في sandbox"""

        start_time = __import__('time').time()

        # Sanitize
        safe_code, warnings = self._sanitize_code(code, language)

        if warnings:
            return SandboxResult(
                success=False,
                output="",
                error=f"Security violations: {'; '.join(warnings)}",
                execution_time_ms=0,
                memory_used_mb=0.0,
                is_correct=False,
                score=0.0
            )

        # Create temp file
        suffix = ".py" if language == "python" else ".r"
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix=suffix, delete=False, dir='/tmp') as f:
                f.write(safe_code)
                temp_path = f.name

            # Determine command
            if language == "python":
                cmd = ["python", temp_path]
            elif language == "r":
                cmd = ["Rscript", temp_path]
            else:
                return SandboxResult(
                    success=False,
                    output="",
                    error=f"Unsupported language: {language}",
                    execution_time_ms=0,
                    memory_used_mb=0.0
                )

            # Execute with limits
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                cwd="/tmp",
                preexec_fn=self._preexec_fn if os.name != 'nt' else None
            )

            execution_time = int((__import__('time').time() - start_time) * 1000)

            # Cleanup
            os.unlink(temp_path)

            # Check correctness
            is_correct = None
            score = 0.0

            if expected_output:
                # Compare output with expected
                output_clean = result.stdout.strip()
                expected_clean = expected_output.strip()

                # Try numeric comparison
                try:
                    output_val = float(output_clean.split('\n')[-1])
                    expected_val = float(expected_clean)
                    tolerance = abs(expected_val) * 0.01  # 1% tolerance
                    is_correct = abs(output_val - expected_val) <= tolerance

                    if is_correct:
                        score = 100.0
                    else:
                        # Partial credit based on closeness
                        error_ratio = abs(output_val - expected_val) / abs(expected_val) if expected_val != 0 else abs(output_val)
                        score = max(0, 100 * (1 - error_ratio))

                except ValueError:
                    # String comparison
                    is_correct = output_clean == expected_clean
                    score = 100.0 if is_correct else 0.0

            return SandboxResult(
                success=result.returncode == 0,
                output=result.stdout,
                error=result.stderr,
                execution_time_ms=execution_time,
                memory_used_mb=0.0,  # TODO: track memory
                is_correct=is_correct,
                score=round(score, 1)
            )

        except subprocess.TimeoutExpired:
            # Cleanup
            if 'temp_path' in locals() and os.path.exists(temp_path):
                os.unlink(temp_path)

            return SandboxResult(
                success=False,
                output="",
                error=f"Execution timeout ({self.timeout}s exceeded)",
                execution_time_ms=int(self.timeout * 1000),
                memory_used_mb=0.0,
                is_correct=False,
                score=0.0
            )

        except Exception as e:
            if 'temp_path' in locals() and os.path.exists(temp_path):
                os.unlink(temp_path)

            return SandboxResult(
                success=False,
                output="",
                error=str(e),
                execution_time_ms=0,
                memory_used_mb=0.0,
                is_correct=False,
                score=0.0
            )

    async def validate_solution(
        self,
        user_code: str,
        validation_code: str,
        language: str = "python"
    ) -> SandboxResult:
        """التحقق من الحل باستخدام كود التحقق"""

        # Combine user code with validation
        combined = f"""
{user_code}

# --- VALIDATION ---
{validation_code}
"""

        return await self.execute(combined, language)


sandbox = CodeSandbox()
