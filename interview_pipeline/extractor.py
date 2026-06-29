"""
Audio extraction from video files.

Uses imageio-ffmpeg (bundled ffmpeg binary) so users don't need
to install ffmpeg separately. Falls back to system ffmpeg if available.
"""

import subprocess
import shutil
from pathlib import Path
from typing import Optional


def get_ffmpeg() -> str:
    """Return path to ffmpeg executable.

    Priority: system ffmpeg > imageio-ffmpeg bundled binary.
    """
    # Try system ffmpeg first
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg

    # Fall back to imageio-ffmpeg
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise RuntimeError(
            "ffmpeg not found. Install it via:\n"
            "  - System package manager (apt/brew/choco)\n"
            "  - pip install imageio-ffmpeg"
        )


def extract_audio(
    video_path: str,
    output_path: Optional[str] = None,
    sample_rate: int = 16000,
    channels: int = 1,
    codec: str = "pcm_s16le",
) -> Path:
    """Extract audio from video file.

    Args:
        video_path: Path to input video (mkv/mp4/avi/etc.)
        output_path: Path for output WAV. Auto-generated if None.
        sample_rate: Sample rate in Hz (default 16000 for Whisper)
        channels: Audio channels (default 1 mono for Whisper)
        codec: Audio codec (default pcm_s16le = 16-bit PCM WAV)

    Returns:
        Path to extracted audio file.

    Raises:
        FileNotFoundError: If video doesn't exist.
        subprocess.CalledProcessError: If ffmpeg fails.
    """
    video = Path(video_path)
    if not video.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    if output_path is None:
        output_path = video.with_suffix(".wav")
    output = Path(output_path)

    ffmpeg = get_ffmpeg()
    cmd = [
        ffmpeg, "-y",
        "-i", str(video),
        "-vn",                    # no video
        "-acodec", codec,         # 16-bit PCM
        "-ar", str(sample_rate),  # 16kHz
        "-ac", str(channels),     # mono
        str(output),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        raise subprocess.CalledProcessError(
            result.returncode, cmd,
            output=result.stdout,
            stderr=result.stderr,
        )

    if not output.exists():
        raise RuntimeError(f"ffmpeg ran but output file not created: {output}")

    size_mb = output.stat().st_size / (1024 * 1024)
    print(f"  Audio extracted: {output.name} ({size_mb:.1f} MB)")

    return output


def get_audio_duration(audio_path: str) -> float:
    """Get audio duration in seconds using ffprobe."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        try:
            import imageio_ffmpeg
            ffprobe = imageio_ffmpeg.get_ffmpeg_exe().replace("ffmpeg", "ffprobe")
        except ImportError:
            return 0.0

    cmd = [
        ffprobe, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "csv=p=0",
        str(audio_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    try:
        return float(result.stdout.strip())
    except ValueError:
        return 0.0
