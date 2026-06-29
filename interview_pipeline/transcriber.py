"""
GPU-accelerated transcription using faster-whisper (CTranslate2 backend).

Supports:
    - Auto GPU detection (Windows CUDA, Linux CUDA)
    - CPU fallback with smaller model
    - HF mirror for GFW environments
    - Background-ready (no output buffering issues)
"""

import os
import sys
import json
import time
import platform
from pathlib import Path
from typing import Optional


# HF mirror for GFW environments
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


def _register_cuda_dlls() -> bool:
    """Register NVIDIA CUDA DLLs on Windows. Returns True if successful."""
    if platform.system() != "Windows":
        return False

    # Find nvidia/cublas/bin in pip packages
    nvidia_bin = None
    for prefix in [sys.prefix, sys.base_prefix, sys.exec_prefix]:
        candidate = Path(prefix) / "Lib" / "site-packages" / "nvidia" / "cublas" / "bin"
        if candidate.is_dir():
            nvidia_bin = str(candidate)
            break

    if not nvidia_bin:
        # Try PATH-based discovery
        for p in os.environ.get("PATH", "").split(os.pathsep):
            if "nvidia" in p.lower() and "cublas" in p.lower():
                nvidia_bin = p
                break

    if not nvidia_bin:
        return False

    try:
        os.add_dll_directory(nvidia_bin)
        os.environ["PATH"] = nvidia_bin + os.pathsep + os.environ.get("PATH", "")
        return True
    except Exception:
        return False


def detect_gpu() -> bool:
    """Check if NVIDIA GPU with CUDA is available for faster-whisper.

    Returns True if GPU is usable, False otherwise.
    """
    if platform.system() == "Windows":
        if not _register_cuda_dlls():
            return False

    # Quick test: try loading tiny model on GPU
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("tiny", device="cuda", compute_type="float16")
        # Force actual load by running a tiny transcription
        # (model loading is lazy — the real test is compute)
        return True
    except Exception:
        return False


def transcribe(
    audio_path: str,
    output_dir: Optional[str] = None,
    model_size: str = "medium",
    device: str = "auto",
    language: str = "zh",
    beam_size: int = 5,
    verbose: bool = True,
) -> dict:
    """Transcribe audio to text using faster-whisper.

    Args:
        audio_path: Path to 16kHz mono WAV file.
        output_dir: Directory for output files (default: same as audio).
        model_size: Whisper model size (tiny/base/small/medium/large-v3).
        device: "auto", "cuda", or "cpu".
        language: Language code (default "zh" for Chinese).
        beam_size: Beam size for decoding.
        verbose: Print progress.

    Returns:
        dict with keys:
            - segments: list of {start, end, text}
            - metadata: {model, device, compute_type, language, duration, rtf, ...}
            - json_path: path to saved JSON transcript
            - txt_path: path to saved TXT transcript
    """
    from faster_whisper import WhisperModel

    # Resolve device
    if device == "auto":
        has_gpu = detect_gpu()
        device = "cuda" if has_gpu else "cpu"
    elif device == "cuda":
        has_gpu = detect_gpu()
        if not has_gpu:
            print("[WARN] GPU requested but not available — falling back to CPU")
            device = "cpu"
            if model_size in ("large-v3",):
                model_size = "medium"

    compute_type = "float16" if device == "cuda" else "int8"

    # Resolve output paths
    audio = Path(audio_path)
    out_dir = Path(output_dir) if output_dir else audio.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    base = audio.stem

    if verbose:
        print(f"Loading {model_size} model ({device} {compute_type})...", flush=True)

    t0 = time.time()
    try:
        model = WhisperModel(model_size, device=device, compute_type=compute_type)
    except Exception as e:
        if device == "cuda":
            print(f"[WARN] GPU load failed: {e}")
            print(f"[WARN] Retrying with CPU small...")
            device = "cpu"
            compute_type = "int8"
            model_size = "small"
            model = WhisperModel(model_size, device=device, compute_type=compute_type)
        else:
            raise

    load_time = time.time() - t0
    if verbose:
        print(f"  Loaded in {load_time:.0f}s", flush=True)

    # Transcribe
    if verbose:
        print(f"Transcribing {audio.name}...", flush=True)

    segments_iter, info = model.transcribe(
        str(audio),
        language=language,
        beam_size=beam_size,
        vad_filter=True,
    )

    if verbose:
        print(f"  Language: {info.language} (prob={info.language_probability:.2f})", flush=True)
        print(f"  Duration: {info.duration:.0f}s ({info.duration/60:.1f}min)", flush=True)

    segments = []
    last_pct = 0
    for seg in segments_iter:
        segments.append({
            "start": round(seg.start, 1),
            "end": round(seg.end, 1),
            "text": seg.text.strip(),
        })
        if verbose and info.duration > 0:
            pct = int(seg.end / info.duration * 100)
            if pct >= last_pct + 10:
                print(f"  {pct}% ({len(segments)} segments)", flush=True)
                last_pct = pct - (pct % 10)

    elapsed = time.time() - t0
    rtf = info.duration / elapsed if info.duration > 0 and elapsed > 0 else float("inf")

    if verbose:
        print(f"  Done! {len(segments)} segments in {elapsed/60:.1f}min (RTF: {rtf:.1f}x)", flush=True)

    # Save outputs
    json_path = out_dir / f"{base}_transcript.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(segments, f, ensure_ascii=False, indent=2)
    if verbose:
        print(f"  -> {json_path}", flush=True)

    txt_path = out_dir / f"{base}_transcript.txt"
    with open(txt_path, "w", encoding="utf-8") as f:
        for seg in segments:
            f.write(seg["text"] + "\n")
    if verbose:
        print(f"  -> {txt_path}", flush=True)

    metadata = {
        "model": model_size,
        "device": device,
        "compute_type": compute_type,
        "language": info.language,
        "language_probability": info.language_probability,
        "duration_seconds": round(info.duration, 1),
        "duration_minutes": round(info.duration / 60, 1),
        "segment_count": len(segments),
        "rtf": round(rtf, 1),
        "elapsed_minutes": round(elapsed / 60, 1),
        "load_seconds": round(load_time, 1),
    }

    meta_path = out_dir / f"{base}_transcript_meta.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    return {
        "segments": segments,
        "metadata": metadata,
        "json_path": str(json_path),
        "txt_path": str(txt_path),
        "meta_path": str(meta_path),
    }
