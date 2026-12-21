"""Gemini through Vertex AI *Express Mode* (official Google Gen AI SDK): an extra "eyes and ears" reviewer for our videos.

Express Mode keys start with "AQ." and work on aiplatform.googleapis.com (not on generativelanguage.googleapis.com).
Auth: the key is read ONLY from the environment variable GEMINI_API_KEY; the SDK sends it in the `x-goog-api-key`
header (never Bearer, never in the URL we build, never printed or logged). Free tier only: no billing, no project/location.
Model: GEMINI_MODEL, default gemini-2.5-flash.  Requires: pip install google-genai

  python3 tools_gemini.py "your question"                        # text
  python3 tools_gemini.py --video output/clip.mp4 "review this"   # watches AND listens to a (small) video
"""
import os, subprocess, sys, tempfile

MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")


class GeminiError(RuntimeError):
    pass


def _client():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if not k:
        raise GeminiError("GEMINI_API_KEY is not set (add it as an environment variable in the environment settings).")
    try:
        from google import genai
    except ImportError:
        raise GeminiError("google-genai is not installed: pip install google-genai") from None
    return genai.Client(vertexai=True, api_key=k)  # Vertex AI Express Mode


def _scrub(e):
    # SDK errors carry Google's status + message, never the key; still cut them short.
    return str(e).replace(os.environ.get("GEMINI_API_KEY", "\0"), "[key]")[:400]


def ask(prompt, parts=None, model=None):
    c = _client()
    try:
        r = c.models.generate_content(model=model or MODEL, contents=[prompt] + (parts or []))
        return r.text or ""
    except Exception as e:
        raise GeminiError(f"{type(e).__name__}: {_scrub(e)}") from None


def review_video(path, prompt, max_mb=18):
    """Re-encode small (720p, 24 fps) so it fits inline, then ask Gemini about the picture and the sound."""
    from google.genai import types
    with tempfile.TemporaryDirectory() as d:
        small = os.path.join(d, "s.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", "scale=-2:720,fps=24", "-c:v", "libx264", "-crf", "30",
                        "-preset", "veryfast", "-c:a", "aac", "-b:a", "96k", small], check=True)
        if os.path.getsize(small) > max_mb * 1e6:
            raise GeminiError("clip too large for inline upload; trim it first")
        data = open(small, "rb").read()
    return ask(prompt, [types.Part.from_bytes(data=data, mime_type="video/mp4")])


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if a[:1] == ["--video"]:
            print(review_video(a[1], " ".join(a[2:]) or "Review this video: visuals, narration, captions, pacing."))
        else:
            print(ask(" ".join(a) or "Say hello in five words."))
    except GeminiError as e:
        sys.exit(f"error: {e}")
