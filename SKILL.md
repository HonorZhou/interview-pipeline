---
name: interview-pipeline
description: 当用户发送面试视频文件（.mkv/.mp4/.avi）或说「处理面试」「分析面试」时使用。端到端处理 OBS 录制的面试视频 → 语音转写 → AI 分析 → Obsidian 笔记。本 skill 只处理面试视频，不处理纯音频文件或非面试类视频。
version: 1.1.0
category: productivity
metadata:
  hermes:
    tags: [interview, transcription, whisper, obsidian, job-hunting]
---

# Interview Pipeline — 面试视频一键处理

端到端面试视频处理流水线。接收 OBS 录制的面试视频，自动完成：音频提取 → faster-whisper 转写 → LLM 深度分析 → Obsidian vault 笔记 + xlsx 投递表更新。

## 何时触发

- 用户发送 `.mkv` / `.mp4` / `.avi` 面试视频文件
- 用户说「处理这个面试」「分析这段面试」「转写面试」
- 用户提到「面试 pipeline」或 `interview-pipeline` 命令

**不使用的情况**：纯音频文件、非面试类视频、用户明确说「手动分析」。

## 触发后的执行流程

```
视频文件 → Step1: 音频提取 → Step2: 转写 → Step3: AI分析 → Step4: Obsidian笔记 → Step5: xlsx更新
```

### Step 1: 音频提取

```bash
# 使用 imageio-ffmpeg（Windows 无需系统 ffmpeg）
python -c "
import imageio_ffmpeg, subprocess
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
subprocess.run([ffmpeg, '-y', '-i', '<video>', '-vn', '-acodec', 'pcm_s16le',
    '-ar', '16000', '-ac', '1', '<output>.wav'])
"
```

### Step 2: 转写

首选 GPU（CUDA），不可用时降级 CPU small。详见 `references/gotchas.md` 的 CUDA DLL 配置。

### Step 3: AI 分析

使用 LLM 按 `templates/interview_note.md` 模板提取：基本信息、面试流程、亮点、短板、面试官原话、核心诊断、行动项。

**关键要求**：引用转写原文作为证据（`> 面试官：...`），短板按 🔴🔴🔴 > 🔴🔴 > 🔴 > ⚠️ 排序。

### Step 4-5: 写入 Obsidian + 更新 xlsx

笔记写入 `<vault>/03-职业规划/面试记录-<公司>-<岗位>-<日期>.md`，同时归档转写文件和音频。更新投递表 `机器人公司简历投递表.xlsx`。xlsx 不存在时按 `references/xlsx-recreation-schema.md` 重建。

## Gotchas

> 这些是仅靠读代码永远推断不出来的坑——每条都是生产环境踩出来的。

### Windows CUDA DLL

faster-whisper 在 Windows 上加载 CUDA 时报 `cublas64_12.dll not found`。必须：

1. `pip install nvidia-cublas-cu12`
2. `os.add_dll_directory(<site-packages>/nvidia/cublas/bin)` 在 import faster_whisper 之前
3. 或设置 `CUDA_DLL_PATH` 环境变量并加入 `PATH`

### HF Mirror 是刚需

国内网络无法直接访问 huggingface.co。必须设置 `HF_ENDPOINT=https://hf-mirror.com`，否则模型加载会 hang（0% CPU，实际在等网络超时）。

### imageio-ffmpeg 的 ffprobe 不存在

`imageio-ffmpeg` 只提供 `ffmpeg` 二进制，不提供 `ffprobe`。`get_audio_duration()` 的 fallback 逻辑是：把 `ffmpeg` 路径里的 `ffmpeg` 替换成 `ffprobe`，但在某些版本里这个文件实际不存在。获取时长可能返回 0.0。

### OBS 默认输出格式

OBS 默认输出 `.mkv`（防止崩溃丢文件）。不要假设视频是 `.mp4`。支持格式：`.mkv .mp4 .avi .mov .webm .flv`。

### faster-whisper 模型加载是懒加载

`WhisperModel("tiny", device="cuda")` 构造成功不代表 GPU 可用——真正的 CUDA 初始化在第一次 `transcribe()` 调用时发生。如果此时 CUDA 不可用，会在转写中途抛出 RuntimeError。

### watch 模式的竞态

`watch` 命令检测到新文件后立即处理，但 OBS 可能还在写入文件末尾。如果文件大小在 5 秒内未变化，才视为写入完成。当前实现没有这个等待逻辑——大文件可能在转写时截断。

## 环境要求

| 组件 | 用途 | 必需 |
|------|------|:---:|
| faster-whisper | 语音转写 | ✅ |
| imageio-ffmpeg | 音频提取 | ✅ |
| openai | LLM 分析（兼容 DeepSeek/Ollama） | ⚠️ |
| openpyxl | xlsx 投递表更新 | ⚠️ |
| nvidia-cublas-cu12 | GPU 加速（Windows） | ⚠️ |

## 记忆机制

本 skill 在 `~/.interview-pipeline/` 目录下维护运行状态：

```
~/.interview-pipeline/
├── config.yaml        # 用户配置
├── history.jsonl      # 运行历史（每条一行 JSON）
└── cache/             # 模型缓存
```

`history.jsonl` 记录每次 pipeline 运行的元数据，用于跨面试模式分析（如「同一短板在 3 次面试中反复出现」）。

## 相关资源

- `references/gotchas.md` — 完整坑点清单（持续更新）
- `references/environment-attribution.md` — 区分个人短板与环境约束
- `references/xlsx-recreation-schema.md` — 投递表重建 schema
- `templates/interview_note.md` — 分析笔记模板
- `scripts/run_pipeline.sh` — 快速命令行编排脚本
