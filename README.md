# 🎙️ Interview Pipeline

> OBS 录制 → 语音转写 → AI 分析 → Obsidian 笔记，一条命令全搞定。

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![faster-whisper](https://img.shields.io/badge/whisper-faster--whisper-orange.svg)](https://github.com/SYSTRAN/faster-whisper)

**Interview Pipeline** 是一个命令行工具，用于将面试视频自动转化为结构化分析笔记。

你只需要用 OBS 录下视频，剩下的交给它：

```
interview-pipeline process interview.mkv -c 巢匠 -r ROS开发 -d 2026-06-18
```

```
[1/4] Extracting audio...  →  84.9 MB WAV
[2/4] Transcribing...       →  46min audio, 3.7min, RTF 12.7x (GPU)
[3/4] Analyzing...          →  LLM structured analysis
[4/4] Saving to Obsidian... →  面试记录-巢匠-ROS开发-2026-06-18.md
```

## ✨ 功能

- 🎬 **视频音频提取** — 支持 mkv/mp4/avi，自动使用 imageio-ffmpeg（无需安装 ffmpeg）
- 🚀 **GPU 加速转写** — faster-whisper + CTranslate2，RTX 3050 Ti 上 46min 音频仅需 3.7 分钟
- 🧠 **AI 面试分析** — 接入 OpenAI / DeepSeek / Ollama，自动提取面试亮点、短板、行动项
- 📝 **Obsidian 集成** — 结构化笔记直接写入 Obsidian vault，含转写原文和元数据
- 📊 **投递跟踪** — 可选 xlsx 投递记录表更新
- 👁️ **Watch 模式** — 监控 OBS 输出目录，新视频自动处理
- 🌐 **GFW 友好** — 内置 HF Mirror，国内直连下载模型

## 📦 安装

```bash
pip install interview-pipeline

# GPU 加速（可选）
pip install interview-pipeline[gpu]
```

### 依赖

| 组件 | 用途 | 必需 |
|------|------|:---:|
| faster-whisper | 语音转写 | ✅ |
| imageio-ffmpeg | 音频提取 | ✅ |
| openai | LLM 分析 | ⚠️ 可选 |
| openpyxl | xlsx 投递表 | ⚠️ 可选 |
| nvidia-cublas-cu12 | GPU 加速 | ⚠️ 可选 |

## 🚀 快速开始

### 1. 初始化配置

```bash
interview-pipeline config --init
```

编辑 `~/.interview-pipeline/config.yaml`：

```yaml
whisper:
  model: medium        # 中文面试推荐 medium
  device: auto         # 自动检测 GPU
  language: zh

llm:
  provider: deepseek   # openai / deepseek / ollama
  api_key: ${DEEPSEEK_API_KEY}
  base_url: https://api.deepseek.com/v1
  model: deepseek-chat

obsidian:
  vault_path: ~/Documents/Obsidian Vault
  output_dir: 03-职业规划
```

### 2. 处理面试视频

```bash
# 完整流程
interview-pipeline process interview.mkv \
  --company 巢匠 \
  --role ROS开发工程师 \
  --date 2026-06-18

# 仅提取音频
interview-pipeline extract interview.mkv

# 仅转写
interview-pipeline transcribe audio.wav --model medium --device cuda

# 监控 OBS 输出目录
interview-pipeline watch ~/Videos/OBS/
```

### 3. 输出

```
Obsidian Vault/03-职业规划/
├── 面试记录-巢匠-ROS开发工程师-2026-06-18.md    ← AI 分析笔记
├── 面试音频-巢匠-2026-06-18.wav                 ← 音频归档
├── 面试音频-巢匠-2026-06-18_transcript.json     ← 结构化转写
├── 面试音频-巢匠-2026-06-18_transcript.txt      ← 纯文本转写
└── 面试音频-巢匠-2026-06-18_transcript_meta.json ← 元数据
```

## ⚡ 性能

| 模型 | 大小 | GPU (RTX 3050 Ti) | CPU | 中文质量 |
|------|------|:---:|:---:|:---:|
| `small` | ~500MB | ~40x RTF | ~6x RTF | 🟡 可读，偶有错词 |
| `medium` | ~1.5GB | ~25x RTF | ~3x RTF | 🟢 **推荐** |
| `large-v3` | ~3GB | ~10x RTF | ~1x RTF | 🟢 最佳 |

46 分钟面试：medium + GPU ≈ **3.7 分钟**，RTF 12.7x

## 🛠️ 命令参考

| 命令 | 说明 |
|------|------|
| `process` | 完整流程：提取 → 转写 → 分析 → 保存 |
| `extract` | 仅从视频提取音频 |
| `transcribe` | 仅转写音频 |
| `config` | 管理配置文件 |
| `watch` | 监控目录，新视频自动处理 |

## 🌐 国内使用

自动设置 HF Mirror (`https://hf-mirror.com`) 下载模型，无需科学上网。

如果 GPU 转写报 `cublas64_12.dll` 错误：

```bash
pip install nvidia-cublas-cu12
```

## 🤝 贡献

欢迎 Issue 和 PR！

## 📄 License

MIT
