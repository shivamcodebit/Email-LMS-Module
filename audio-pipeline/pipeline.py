"""Audio pipeline: clean (ffmpeg) -> transcribe (Whisper large-v3) -> LLM structure (Groq, chunked) -> DOCX -> email."""

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv

PACKAGE_DIR = Path(__file__).resolve().parent
EMAIL_MODULE_ROOT = PACKAGE_DIR.parent

sys.path.insert(0, str(EMAIL_MODULE_ROOT))

load_dotenv(PACKAGE_DIR / ".env")
load_dotenv(EMAIL_MODULE_ROOT / ".env")

from email_module.email_sender import send_notes_email

TEMP_DIR = PACKAGE_DIR / "temp"
OUTPUT_DIR = PACKAGE_DIR / "output"

try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None


def clean_audio(input_path: Path, output_path: Path, denoise: bool = True) -> bool:
    if denoise:
        cmd = [
            "ffmpeg", "-y",
            "-i", str(input_path),
            "-af", "highpass=f=200, lowpass=f=3000, afftdn",
            "-ar", "16000", "-ac", "1",
            str(output_path),
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-i", str(input_path),
            "-ar", "16000", "-ac", "1",
            str(output_path),
        ]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return True
    except subprocess.CalledProcessError as e:
        print(f"FFmpeg error: {e.stderr.decode()}")
        return False


def transcribe_whisper(audio_path: Path, model_size: str = "large-v3") -> str:
    if not WhisperModel:
        raise ImportError("faster-whisper is not installed.")

    import torch
    device = "cuda" if torch.cuda.is_available() else "cpu"
    try:
        model = WhisperModel(model_size, device=device, compute_type="float16")
    except Exception as e:
        print(f"CUDA failed: {e}. Falling back to CPU...")
        model = WhisperModel(model_size, device="cpu", compute_type="int8")

    segments, info = model.transcribe(str(audio_path), beam_size=5)
    return " ".join(seg.text for seg in segments)


def _chunk_text(text: str, max_chars: int = 4000) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    chunks, current = [], []
    total = 0
    for p in paragraphs:
        if total + len(p) > max_chars and current:
            chunks.append("\n\n".join(current))
            current, total = [], 0
        current.append(p)
        total += len(p)
    if current:
        chunks.append("\n\n".join(current))
    return chunks if chunks else [text]


def _groq_structure_chunk(chunk: str, groq_key: str, chunk_index: int, total_chunks: int) -> list[dict]:
    prompt = (
        f"You are an educational content organizer. This is chunk {chunk_index + 1} of {total_chunks} "
        f"of a lecture transcript. Organize it into study note sections.\n"
        "Fix grammar, remove filler, keep all technical content. "
        "Use LaTeX for math: $...$ or $$...$$.\n"
        "Return ONLY a JSON array of section objects, no markdown wrapping:\n"
        '[{"heading": "...", "content": "..."}]\n\n'
        f"CHUNK:\n\n{chunk}"
    )
    resp = httpx.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {groq_key}"},
        json={
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
            "max_tokens": 2048,
        },
        timeout=120,
    )
    resp.raise_for_status()
    text = resp.json()["choices"][0]["message"]["content"]
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def _groq_structured_content(transcript: str, groq_key: str) -> dict:
    chunks = _chunk_text(transcript, max_chars=4000)
    print(f"[Groq] Splitting transcript into {len(chunks)} chunks (rate-limit safe)")

    all_sections = []
    for i, chunk in enumerate(chunks):
        print(f"[Groq] Structuring chunk {i + 1}/{len(chunks)}...")
        retries = 3
        for attempt in range(retries):
            try:
                sections = _groq_structure_chunk(chunk, groq_key, i, len(chunks))
                all_sections.extend(sections)
                break
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    wait = 5 * (attempt + 1) ** 2
                    print(f"[Groq] Rate limited. Retrying in {wait}s (attempt {attempt + 1}/{retries})...")
                    time.sleep(wait)
                else:
                    raise
        if i < len(chunks) - 1:
            time.sleep(3)

    return {"title": "", "sections": all_sections}


def _create_docx(structured: dict, chapter_title: str, student_name: str, output_path: Path):
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()

    title = doc.add_heading(chapter_title, level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = meta.add_run(f"{student_name}  |  {datetime.now().strftime('%B %d, %Y')}")
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor(100, 100, 100)

    doc.add_paragraph()

    for section in structured.get("sections", []):
        heading = section.get("heading", "")
        if heading:
            doc.add_heading(heading, level=1)
        content = section.get("content", "")
        for para_text in content.split("\n\n"):
            para_text = para_text.strip()
            if para_text:
                p = doc.add_paragraph(para_text)
                p.paragraph_format.space_after = Pt(6)

    doc.save(str(output_path))


def run_pipeline(
    audio_path: Path,
    student_email: str,
    student_name: str,
    chapter_title: str,
) -> dict:
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    clean_wav = TEMP_DIR / f"cleaned_{audio_path.stem}.wav"
    transcript_txt = TEMP_DIR / f"transcript_{audio_path.stem}.txt"
    docx_path = OUTPUT_DIR / f"{audio_path.stem}_notes.docx"

    try:
        ok = clean_audio(audio_path, clean_wav, denoise=True)
        if not ok:
            return {"success": False, "message": "Audio cleaning failed", "docx_path": None}

        transcript = transcribe_whisper(clean_wav, model_size="large-v3")
        transcript_txt.write_text(transcript, encoding="utf-8")

        groq_raw = os.getenv("GROQ_API_KEY", "")
        if groq_raw and groq_raw != "YOUR_GROQ_KEY":
            first_key = [k.strip() for k in groq_raw.split(",")][0]
            structured = _groq_structured_content(transcript, first_key)
        else:
            structured = {
                "title": chapter_title,
                "sections": [{"heading": "Transcript", "content": transcript}],
            }

        _create_docx(structured, chapter_title, student_name, docx_path)

        email_result = send_notes_email(
            student_email=student_email,
            student_name=student_name,
            chapter_title=chapter_title,
            docx_file_path=str(docx_path),
        )

        return {
            "success": email_result["success"],
            "message": email_result["message"],
            "docx_path": str(docx_path),
        }
    except Exception as e:
        return {
            "success": False,
            "message": str(e),
            "docx_path": str(docx_path) if docx_path.exists() else None,
        }
    finally:
        for f in [clean_wav, transcript_txt]:
            if f.exists():
                f.unlink()
