# Gotchas — 完整坑点清单

> 持续更新：每次踩坑后立刻回写到对应章节。这是本 skill 含金量最高的内容。

## Windows CUDA DLL

**症状**：`RuntimeError: Library cublas64_12.dll not found`

**原因**：faster-whisper 需要 NVIDIA CUDA 运行时库，但 pip 安装的 `nvidia-cublas-cu12` 不会自动注册 DLL 搜索路径。

**解决**：
```python
import os, sys, platform
from pathlib import Path

if platform.system() == "Windows":
    for prefix in [sys.prefix, sys.base_prefix]:
        cublas_bin = Path(prefix) / "Lib" / "site-packages" / "nvidia" / "cublas" / "bin"
        if cublas_bin.is_dir():
            os.add_dll_directory(str(cublas_bin))
            os.environ["PATH"] = str(cublas_bin) + os.pathsep + os.environ.get("PATH", "")
            break
```

⚠️ `os.add_dll_directory()` 必须在 `import faster_whisper` 之前调用——Python 3.8+ 不再支持运行时修改 DLL 搜索路径。

**替代方案**：设置环境变量后启动：
```bash
export CUDA_DLL_PATH="/path/to/venv/Lib/site-packages/nvidia/cublas/bin"
export PATH="$CUDA_DLL_PATH:$PATH"
```

## HF Mirror — 模型下载 hang

**症状**：`WhisperModel("medium")` 构造后卡住，进程 0% CPU，无错误输出。

**原因**：faster-whisper 调用 huggingface_hub 下载模型，国内直连 `huggingface.co` 被 GFW 阻断，TCP 连接超时通常在 30-120 秒后才报错，期间进程表现为 hang。

**解决**：
```bash
export HF_ENDPOINT=https://hf-mirror.com
# 或在 Python 中：
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
```

⚠️ 此设置必须在 `from faster_whisper import WhisperModel` 之前。

## imageio-ffmpeg 的 ffprobe 缺失

**症状**：`get_audio_duration()` 返回 0.0，但转写正常运行。

**原因**：`imageio-ffmpeg` 只打包了 `ffmpeg` 二进制，不包含 `ffprobe`。代码的 fallback 逻辑是把 ffmpeg 路径里的 `ffmpeg` 替换成 `ffprobe`，但 imageio-ffmpeg 不同版本的目录结构不同，替换后的路径可能不存在。

**影响**：仅影响时长显示，不影响转写质量和分析。可以接受返回 0.0。

**修复方向**：用 ffmpeg 读取时长代替 ffprobe：
```bash
ffmpeg -i audio.wav -f null - 2>&1 | grep Duration
```

## GPU 检测的假阳性

**症状**：`detect_gpu()` 返回 True，但实际转写时报 CUDA 错误。

**原因**：`detect_gpu()` 中 `WhisperModel("tiny", device="cuda")` 的构造不会真正初始化 CUDA——CTranslate2 的模型加载是懒加载。真正的 CUDA 初始化发生在第一次 `transcribe()` 调用时。

**解决**：在 `detect_gpu()` 中实际跑一次微型转写：
```python
model = WhisperModel("tiny", device="cuda", compute_type="float16")
# 强制触发 CUDA 初始化
segments, _ = model.transcribe(np.zeros(16000, dtype=np.float32), language="zh")
```

⚠️ 这会增加 1-2 秒检测时间，但结果是确定的。

## OBS 输出格式陷阱

**症状**：用户给了 `.mp4` 路径但文件不存在。

**原因**：OBS 默认录制格式是 `.mkv`（防止录制崩溃时丢失全部视频）。用户可能手动 remux 为 `.mp4`，也可能没有。

**最佳实践**：
1. 先用 `.mkv` 查找
2. 不存在时尝试 `.mp4`
3. 支持所有常见格式：`.mkv .mp4 .avi .mov .webm .flv`

## watch 模式的竞态条件

**症状**：`watch` 命令检测到新视频后立即处理，转写结果只有视频前半段。

**原因**：OBS 正在写入文件时，`watch` 的 `glob` 已经发现了文件。文件大小在持续增长，但 pipeline 已经开始读。

**修复**：检测到新文件后等待文件大小稳定（5 秒内无变化）再处理：
```python
import time
prev_size = -1
while True:
    cur_size = p.stat().st_size
    if cur_size == prev_size and cur_size > 0:
        break
    prev_size = cur_size
    time.sleep(5)
```

## Whisper 中文转写的数字/英文混读

**症状**：转写中文面试时，英文术语和数字经常出错。

**原因**：Whisper 对中英混读场景的准确率低于纯中文。面试中常见：ROS、ROS2、SLAM、PID、IMU 等术语，以及版本号。

**缓解**：
- medium 模型对术语的处理明显优于 small
- 设置 `language="zh"` 而非 auto-detect 能减少误判
- 无需 special tokens——faster-whisper 会自动处理

## xlsx 写入的并发问题

**症状**：pipeline 写 xlsx 时，用户正在 Obsidian 中打开同名文件查看。

**原因**：Windows 文件锁机制——如果 Excel 已打开文件，openpyxl 写入会报 `PermissionError`。

**缓解**：写入前加 try/except，失败时保存到临时路径并提示用户手动覆盖。
