# 🎙️ Interview Pipeline

> OBS 录制 → 语音转写 → AI 分析 → Obsidian 笔记，一条命令全搞定。

[![Python](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![faster-whisper](https://img.shields.io/badge/whisper-faster--whisper-orange.svg)](https://github.com/SYSTRAN/faster-whisper)

## 这是什么

面试视频一键处理工具。用 OBS 录下视频面试，剩下的自动完成：

```bash
interview-pipeline process interview.mkv -c 巢匠 -r ROS开发 -d 2026-06-18
```

```
[1/4] Extracting audio...  →  84.9 MB WAV
[2/4] Transcribing...       →  46min audio, 3.7min, RTF 12.7x (GPU)
[3/4] Analyzing...          →  LLM structured analysis
[4/4] Saving to Obsidian... →  面试记录-巢匠-ROS开发-2026-06-18.md
```

## 输出

```
Obsidian Vault/03-职业规划/
├── 面试记录-巢匠-ROS开发工程师-2026-06-18.md    ← AI 分析笔记
├── 面试音频-巢匠-2026-06-18.wav                 ← 音频归档
├── 面试音频-巢匠-2026-06-18_transcript.json     ← 结构化转写
└── 面试音频-巢匠-2026-06-18_transcript.txt      ← 纯文本转写
```

## 安装

```bash
pip install interview-pipeline

# GPU 加速（Windows 必装 nvidia-cublas-cu12）
pip install interview-pipeline[gpu]
```

⚠️ **Windows 用户必读**：安装 `nvidia-cublas-cu12` 后 CUDA DLL 不会自动注册，详见 [Gotchas → Windows CUDA DLL](references/gotchas.md#windows-cuda-dll)。

## ⚡ 模型选择

| 模型 | 大小 | GPU (RTX 3050 Ti) | CPU | 中文质量 |
|------|------|:---:|:---:|:---:|
| `small` | ~500MB | ~40x RTF | ~6x RTF | 🟡 可读，偶有错词 |
| `medium` | ~1.5GB | ~25x RTF | ~3x RTF | 🟢 **推荐** |
| `large-v3` | ~3GB | ~10x RTF | ~1x RTF | 🟢 最佳 |

46 分钟面试：medium + GPU ≈ **3.7 分钟**。

## 🕳️ 常见坑

| 症状 | 原因 | 解决 |
|------|------|------|
| 转写 hang，0% CPU | 模型下载被墙 | `export HF_ENDPOINT=https://hf-mirror.com` |
| `cublas64_12.dll not found` | CUDA DLL 未注册 | `pip install nvidia-cublas-cu12` + 注册 DLL |
| `detect_gpu()` 返回 True 但转写报错 | CTranslate2 懒加载，构造时不做 CUDA 初始化 | 安装 `nvidia-cublas-cu12` |
| 转写结果只有一半 | OBS 还在写文件，pipeline 提前开始读 | 等待文件大小稳定后再处理 |

完整坑点清单：[references/gotchas.md](references/gotchas.md)

## 🤖 AI Agent 集成

本仓库包含 Claude Code / Hermes 兼容的 [SKILL.md](SKILL.md)，支持：

- **渐进式触发**：当 Agent 检测到面试视频时自动激活
- **Gotchas 注入**：执行前加载已知坑点，避免重复踩坑
- **记忆机制**：`~/.interview-pipeline/history.jsonl` 记录运行历史，支持跨面试模式分析
- **环境归因**：[references/environment-attribution.md](references/environment-attribution.md) 区分个人短板与环境约束

## 📁 仓库结构

```
interview-pipeline/
├── SKILL.md                      # AI Agent skill 入口
├── README.md                     # 人类阅读文档
├── interview_pipeline/           # Python 包
│   ├── cli.py                    # 5 个子命令: process/extract/transcribe/config/watch
│   ├── extractor.py              # 音频提取 (imageio-ffmpeg)
│   ├── transcriber.py            # GPU/CPU 转写 (faster-whisper)
│   ├── analyzer.py               # LLM 分析 (OpenAI/DeepSeek/Ollama)
│   ├── obsidian.py               # Obsidian vault 集成
│   └── config.py                 # YAML 配置管理
├── references/                   # 参考资料（Agent 按需加载）
│   ├── gotchas.md                # 完整坑点清单
│   ├── environment-attribution.md # 环境归因框架
│   └── xlsx-recreation-schema.md # 投递表重建 schema
├── templates/
│   └── interview_note.md         # 分析笔记模板
└── scripts/
    └── run_pipeline.sh           # 快速命令行编排
```

## 🌐 国内使用

自动设置 HF Mirror (`https://hf-mirror.com`) 下载模型，无需科学上网。

## 📄 License

MIT
