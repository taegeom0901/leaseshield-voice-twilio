"""Scan intake: a photo, a PDF or a bundled demo scan becomes contract text.

Order of resolution for an image:
  1. the bundled sample scans (hash match) — works with no key, no network;
  2. a vision model when OPENAI_API_KEY / GEMINI_API_KEY is set;
  3. a local OCR engine (rapidocr) when it is installed.
A PDF is read as text with PyMuPDF first, which needs no model at all.

Whatever the route, the result carries line boxes when it has them, so the UI
can draw the red flag on the exact printed line.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "assets" / "samples"

_MANIFEST: dict | None = None


def manifest() -> dict:
    global _MANIFEST
    if _MANIFEST is None:
        path = SAMPLES / "manifest.json"
        _MANIFEST = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"samples": []}
    return _MANIFEST


def samples() -> list[dict]:
    return [
        {
            "id": s["id"],
            "preset": s["preset"],
            "lang": s["lang"],
            "label": s["label"],
            "label_en": s["label_en"],
            "file": s["file"],
            "url": f"/assets/samples/{s['file']}",
            "width": s["width"],
            "height": s["height"],
            "bytes": s["bytes"],
            "chars": len(s["text"]),
            "lines": len(s["lines"]),
        }
        for s in manifest()["samples"]
    ]


def sample_by_id(sid: str) -> dict | None:
    for s in manifest()["samples"]:
        if s["id"] == sid:
            return s
    return None


def sample_by_hash(digest: str) -> dict | None:
    for s in manifest()["samples"]:
        if s.get("sha256") == digest:
            return s
    return None


# ---------------------------------------------------------------- providers

OPENAI_MODEL = os.environ.get("OPENAI_VISION_MODEL", "gpt-4o-mini")
GEMINI_MODEL = os.environ.get("GEMINI_VISION_MODEL", "gemini-2.0-flash")


def vision_provider() -> str | None:
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return "gemini"
    return None


def local_ocr_available() -> bool:
    try:
        import rapidocr_onnxruntime  # noqa: F401

        return True
    except Exception:
        return False


def capabilities() -> dict:
    return {
        "vision": vision_provider(),
        "local_ocr": local_ocr_available(),
        "pdf_text": _pdf_available(),
        "bundled_samples": len(manifest()["samples"]),
        "openai_model": OPENAI_MODEL if os.environ.get("OPENAI_API_KEY") else None,
        "gemini_model": GEMINI_MODEL if (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")) else None,
    }


def _pdf_available() -> bool:
    try:
        import pymupdf  # noqa: F401

        return True
    except Exception:
        return False


VISION_PROMPT = """You are an OCR engine for residential tenancy contracts.
Transcribe the document exactly as printed, keeping the clause numbering, the
original language and the original line breaks. Do not summarise, translate,
correct or explain. Output plain text only, with no markdown fences.
If a line is unreadable, write [unreadable]."""


def _openai_vision(png: bytes, mime: str = "image/png") -> str:
    import urllib.request

    key = os.environ.get("OPENAI_API_KEY", "")
    body = {
        "model": OPENAI_MODEL,
        "temperature": 0,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": VISION_PROMPT},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{base64.b64encode(png).decode()}"},
                    },
                ],
            }
        ],
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read())
    return data["choices"][0]["message"]["content"].strip()


def _gemini_vision(png: bytes, mime: str = "image/png") -> str:
    import urllib.request

    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY", "")
    body = {
        "contents": [
            {
                "parts": [
                    {"text": VISION_PROMPT},
                    {"inline_data": {"mime_type": mime, "data": base64.b64encode(png).decode()}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0},
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={key}"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read())
    parts = data["candidates"][0]["content"]["parts"]
    return "\n".join(p.get("text", "") for p in parts).strip()


def _rapidocr(png: bytes) -> tuple[str, list[dict]]:
    import numpy as np
    from PIL import Image
    from rapidocr_onnxruntime import RapidOCR

    engine = _ocr_singleton()
    image = Image.open(io.BytesIO(png)).convert("RGB")
    arr = np.array(image)
    result, _ = engine(arr)
    lines: list[dict] = []
    for box, text, score in result or []:
        xs = [p[0] for p in box]
        ys = [p[1] for p in box]
        lines.append(
            {
                "text": text,
                "bbox": [int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))],
                "score": round(float(score), 3),
            }
        )
    lines.sort(key=lambda l: (l["bbox"][1] // 12, l["bbox"][0]))
    return "\n".join(l["text"] for l in lines), lines


_OCR_ENGINE = None


def _ocr_singleton():
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        from rapidocr_onnxruntime import RapidOCR

        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def _pdf_pages(data: bytes) -> tuple[str, list[dict], list[dict]]:
    import pymupdf

    doc = pymupdf.open(stream=data, filetype="pdf")
    texts: list[str] = []
    pages: list[dict] = []
    for i, page in enumerate(doc):
        texts.append(page.get_text("text"))
        if i < 3:
            pix = page.get_pixmap(dpi=130)
            png = pix.tobytes("png")
            pages.append({"png": png, "width": pix.width, "height": pix.height, "index": i})
    text = "\n".join(texts)
    return text, [], pages


# ---------------------------------------------------------------- main


def extract(data: bytes, filename: str = "", content_type: str = "", sample_hint: str | None = None) -> dict:
    started = time.time()
    digest = hashlib.sha256(data).hexdigest()
    warnings: list[str] = []

    if sample_hint:
        sample = sample_by_id(sample_hint)
        if sample:
            return {
                "ok": True,
                "source": "sample",
                "engine": "bundled-scan",
                "text": sample["text"],
                "lines": sample["lines"],
                "pages": [],
                "sample_id": sample["id"],
                "preset": sample["preset"],
                "confidence": 0.99,
                "ms": int((time.time() - started) * 1000),
                "warnings": [],
            }

    is_pdf = data[:4] == b"%PDF" or content_type == "application/pdf" or filename.lower().endswith(".pdf")
    if is_pdf:
        if not _pdf_available():
            return {"ok": False, "reason": "pdf_unavailable", "warnings": ["PyMuPDF is not installed"]}
        text, lines, pages = _pdf_pages(data)
        if len(text.strip()) < 40:
            warnings.append("PDF has little extractable text — it may be a scan; falling back to OCR.")
            if pages:
                return extract(pages[0]["png"], filename + ".png", "image/png")
        return {
            "ok": True,
            "source": "pdf-text",
            "engine": "pymupdf",
            "text": text,
            "lines": lines,
            "pages": pages,
            "confidence": 0.97,
            "ms": int((time.time() - started) * 1000),
            "warnings": warnings,
        }

    # image
    sample = sample_by_hash(digest)
    if sample:
        return {
            "ok": True,
            "source": "sample",
            "engine": "bundled-scan",
            "text": sample["text"],
            "lines": sample["lines"],
            "pages": [{"png": data, "width": sample["width"], "height": sample["height"], "index": 0}],
            "sample_id": sample["id"],
            "preset": sample["preset"],
            "confidence": 0.99,
            "ms": int((time.time() - started) * 1000),
            "warnings": [],
        }

    provider = vision_provider()
    if provider:
        try:
            text = _openai_vision(data) if provider == "openai" else _gemini_vision(data)
            return {
                "ok": True,
                "source": f"vision:{provider}",
                "engine": OPENAI_MODEL if provider == "openai" else GEMINI_MODEL,
                "text": text,
                "lines": [],
                "pages": [{"png": data, "width": 0, "height": 0, "index": 0}],
                "confidence": 0.9,
                "ms": int((time.time() - started) * 1000),
                "warnings": warnings,
            }
        except Exception as exc:  # provider outage -> local OCR is still better than nothing
            warnings.append(f"vision provider failed: {type(exc).__name__}: {exc}")

    if local_ocr_available():
        try:
            text, lines = _rapidocr(data)
            if len(text.strip()) < 30:
                return {
                    "ok": False,
                    "reason": "no_text_found",
                    "warnings": warnings + ["OCR found no text — try a sharper photo."],
                }
            from PIL import Image

            image = Image.open(io.BytesIO(data))
            return {
                "ok": True,
                "source": "local-ocr",
                "engine": "rapidocr",
                "text": text,
                "lines": lines,
                "pages": [{"png": data, "width": image.width, "height": image.height, "index": 0}],
                "confidence": 0.82,
                "ms": int((time.time() - started) * 1000),
                "warnings": warnings,
            }
        except Exception as exc:
            warnings.append(f"local OCR failed: {type(exc).__name__}: {exc}")

    return {
        "ok": False,
        "reason": "no_reader",
        "warnings": warnings
        + [
            "No vision key and no local OCR engine. Set OPENAI_API_KEY or GEMINI_API_KEY, "
            "install rapidocr-onnxruntime, or use a bundled sample scan."
        ],
    }


def attach_boxes(analysis: dict, lines: list[dict]) -> dict:
    """Map clause text onto OCR lines and give each finding a bounding box."""
    if not lines:
        return analysis
    ordered = [l for l in lines if l.get("text")]
    pointer = {i: 0 for i in range(len(ordered))}
    used: set[int] = set()

    for finding in analysis.get("findings", []):
        text = (finding.get("text") or "").strip()
        if not text:
            continue
        boxes = []
        start = 0
        for idx, line in enumerate(ordered):
            if idx in used:
                continue
            probe = line["text"].strip()[:18]
            if not probe:
                continue
            pos = text.find(probe, start)
            if pos < 0:
                pos = text.find(probe)
            if pos >= 0:
                used.add(idx)
                start = pos + len(probe)
                if line.get("bbox"):
                    boxes.append(line["bbox"])
        if boxes:
            x0 = min(b[0] for b in boxes)
            y0 = min(b[1] for b in boxes)
            x1 = max(b[2] for b in boxes)
            y1 = max(b[3] for b in boxes)
            finding["bbox"] = [x0, y0, x1, y1]
            for clause in analysis.get("clauses", []):
                if clause["index"] == finding["clause_index"]:
                    clause["bbox"] = [x0, y0, x1, y1]
    return analysis


def demo_text(preset: str = "kr") -> dict:
    """Text of a bundled sample, for the no-upload demo path."""
    for s in manifest()["samples"]:
        if s["preset"] == preset:
            return s
    return manifest()["samples"][0]
