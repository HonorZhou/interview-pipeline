"""
LLM-based interview analysis.

Takes a transcript and produces structured analysis:
    - Basic info (company, role, interviewer, duration)
    - Q&A flow with performance ratings
    - Strengths and weaknesses
    - Key interviewer quotes
    - Core diagnosis
    - Action items
"""

import json
from typing import Optional
from .config import LLMConfig


INTERVIEW_ANALYSIS_PROMPT = """你是一位资深的面试教练和技术面试官。请分析以下面试转写，按以下结构输出：

## 基本信息
提取：公司、岗位、城市、面试官、时长、薪资范围、融资阶段

## 面试流程
| 阶段 | 内容 | 表现 |
按面试实际阶段列表，每阶段标注 ✅/⚠️/🔴

## ✅ 表现好的
具体亮点，引用面试者原话

## ⚠️ 暴露的短板
按严重程度排序 🔴🔴🔴 > 🔴🔴 > 🔴 > ⚠️
每个短板附面试官追问的 verbatim 引用

## 🚨 面试官关键评价
面试官的原话引用（> 引用格式），特别是有判断性的评价

## 💡 核心诊断
系统性问题和模式识别

## 📋 行动项
| 优先级 | 行动 | 说明 |
P0/P1/P2，具体可执行

请用中文输出，格式为 Markdown。

---

面试转写：
{transcript}
"""


def analyze_with_llm(
    transcript: str,
    config: LLMConfig,
    custom_prompt: Optional[str] = None,
) -> str:
    """Analyze interview transcript using an LLM.

    Args:
        transcript: Full interview transcript text.
        config: LLM configuration (provider, api_key, model, etc.).
        custom_prompt: Optional custom analysis prompt.

    Returns:
        Markdown-formatted analysis report.
    """
    prompt = custom_prompt or INTERVIEW_ANALYSIS_PROMPT
    prompt = prompt.format(transcript=transcript)

    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError(
            "openai package required for LLM analysis. "
            "Install: pip install openai"
        )

    client = OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
    )

    response = client.chat.completions.create(
        model=config.model,
        messages=[
            {"role": "system", "content": "你是一位专业的面试分析师，擅长从面试转写中提取关键信息并给出结构化反馈。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.7,
        max_tokens=4096,
    )

    return response.choices[0].message.content


def analyze_transcript_only(
    transcript: str,
    company: str = "",
    role: str = "",
    date: str = "",
    model_info: Optional[dict] = None,
) -> str:
    """Generate a basic structured note from transcript WITHOUT LLM.

    This is a fallback when no LLM API key is configured.
    It creates the note template with transcript embedded,
    ready for manual analysis.

    Returns:
        Markdown note with transcript embedded.
    """
    lines = transcript.strip().split("\n")
    duration_estimate = len(lines) * 2.5  # rough: ~2.5s per segment
    duration_min = int(duration_estimate / 60)

    model_str = ""
    if model_info:
        model_str = (
            f"faster-whisper **{model_info.get('model', '?')}** 转写 · "
            f"{model_info.get('device', '?')} · "
            f"RTF {model_info.get('rtf', '?')}x"
        )

    note = f"""# 面试记录 - {company} · {role} · {date}

> 视频面试（OBS录制） · ~{duration_min}分钟 · {model_str}

## 基本信息

| 维度 | 内容 |
|---|---|
| 公司 | {company} |
| 岗位 | {role} |
| 面试日期 | {date} |
| 时长 | ~{duration_min}分钟（估算） |

## 转写原文

（以下为 faster-whisper 自动转写，待人工分析）

---

{transcript}

---

## 📋 待分析

> ⚠️ 此笔记由 interview-pipeline 自动生成。
> 配置 LLM API key 以启用 AI 自动分析，或手动填写以上章节。
> 详见: https://github.com/HonorZhou/interview-pipeline
"""
    return note
