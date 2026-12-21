"""Gemini (official Generative Language API) helper: an extra "eyes and ears" reviewer for our videos.

Auth: the key is read ONLY from the environment variable GEMINI_API_KEY and sent in the `x-goog-api-key` header
(never as a Bearer token, never in the URL, never printed or logged). Model: GEMINI_MODEL, default a free-tier one.

  python3 tools_gemini.py "your question"                       # text
  python3 tools_gemini.py --video output/clip.mp4 "review this"  # watches AND listens to a (small) video
"""
import base64, json, os, subprocess, sys, tempfile, urllib.request, urllib.error

API = "https://generativelanguage.googleapis.com/v1beta"
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")  # free-tier compatible; override with GEMINI_MODEL


class GeminiError(RuntimeError):
    pass


def _key():
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if not k:
        raise GeminiError("GEMINI_API_KEY is not set (add it as an environment variable in the environment settings).")
    return k


def _post(path, body, timeout=180):
    req = urllib.request.Request(f"{API}/{path}", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": _key()})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:  # report status + Google's message only; the request (and key) is never echoed
        try:
            msg = json.load(e).get("error", {}).get("message", "")
        except Exception:
            msg = ""
        raise GeminiError(f"HTTP {e.code} from Gemini: {msg[:300]}") from None


def ask(prompt, parts=None, model=None):
    content = [{"text": prompt}] + (parts or [])
    out = _post(f"models/{model or MODEL}:generateContent", {"contents": [{"parts": content}]})
    try:
        return "".join(p.get("text", "") for p in out["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError):
        raise GeminiError("Unexpected Gemini response: " + json.dumps(out)[:300])


def review_video(path, prompt, max_mb=18):
    """Re-encode small (720p, 24 fps) so it fits inline, then ask Gemini about the picture and the sound."""
    with tempfile.TemporaryDirectory() as d:
        small = os.path.join(d, "s.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", "scale=-2:720,fps=24", "-c:v", "libx264", "-crf", "30",
                        "-preset", "veryfast", "-c:a", "aac", "-b:a", "96k", small], check=True)
        if os.path.getsize(small) > max_mb * 1e6:
            raise GeminiError("clip too large for inline upload; trim it first")
        data = base64.b64encode(open(small, "rb").read()).decode()
    return ask(prompt, [{"inline_data": {"mime_type": "video/mp4", "data": data}}])


if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if a[:1] == ["--video"]:
            print(review_video(a[1], " ".join(a[2:]) or "Review this video: visuals, narration, captions, pacing."))
        else:
            print(ask(" ".join(a) or "Say hello in five words."))
    except GeminiError as e:
        sys.exit(f"error: {e}")
