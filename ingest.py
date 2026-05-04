"""
Unified document ingestion for Nexus Learn.
Handles: PDF, audio (.mp3/.wav/.m4a), video (.mp4/.mov/.avi), plain text (.txt)
All formats produce text → fed into rag.index_document()

Transcription: faster-whisper (small model, local, free)
Video audio extraction: ffmpeg subprocess
"""

import os
import subprocess
import tempfile
from pdf_extractor import extract_text_from_pdf

WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL", "small")

_whisper_model = None


def _get_whisper():
    """Lazy-load the Whisper model — only downloaded on first audio/video upload."""
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel
        _whisper_model = WhisperModel(WHISPER_MODEL_SIZE, device="cpu", compute_type="int8")
    return _whisper_model


def _transcribe(audio_path: str) -> str:
    """Transcribe an audio file using faster-whisper."""
    model = _get_whisper()
    segments, _ = model.transcribe(audio_path, beam_size=5)
    return " ".join(seg.text.strip() for seg in segments)


def _extract_audio_from_video(video_path: str) -> str:
    """Use ffmpeg to extract audio track from a video file to a temp .wav file."""
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()
    result = subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-ar", "16000", "-ac", "1", "-f", "wav", tmp.name],
        capture_output=True
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {result.stderr.decode()}")
    return tmp.name


SUPPORTED_EXTENSIONS = {
    "pdf":   [".pdf"],
    "audio": [".mp3", ".wav", ".m4a", ".ogg"],
    "video": [".mp4", ".mov", ".avi", ".mkv"],
    "text":  [".txt", ".md"],
}

ALL_SUPPORTED = [ext for exts in SUPPORTED_EXTENSIONS.values() for ext in exts]


def extract_text(file_path: str) -> str:
    """
    Extract text from any supported file format.

    Args:
        file_path: Path to the uploaded file.

    Returns:
        Extracted/transcribed text string.

    Raises:
        ValueError: If the file format is not supported.
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext in SUPPORTED_EXTENSIONS["pdf"]:
        return extract_text_from_pdf(file_path)

    elif ext in SUPPORTED_EXTENSIONS["text"]:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    elif ext in SUPPORTED_EXTENSIONS["audio"]:
        return _transcribe(file_path)

    elif ext in SUPPORTED_EXTENSIONS["video"]:
        audio_path = _extract_audio_from_video(file_path)
        try:
            return _transcribe(audio_path)
        finally:
            os.unlink(audio_path)

    else:
        raise ValueError(f"Unsupported file format: {ext}")


def get_file_type(file_path: str) -> str:
    """Return a human-readable format label for display in the UI."""
    ext = os.path.splitext(file_path)[1].lower()
    for fmt, exts in SUPPORTED_EXTENSIONS.items():
        if ext in exts:
            return fmt
    return "unknown"
