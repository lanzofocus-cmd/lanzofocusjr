"""Connection test (Gemini Developer API): python3 tests/test_gemini.py   (PASS/FAIL/SKIP; never prints the key)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import tools_gemini as g

k = os.environ.get("GEMINI_API_KEY", "")
if not k:
    sys.exit("SKIP: GEMINI_API_KEY is not set. Add it in the environment settings, start a new session, run again.")
print("key format:", "AI Studio key (AIza)" if k.startswith("AIza") else "NOT an AIza key: create one at aistudio.google.com/apikey (AQ. keys are Vertex AI Express Mode and need billing)", f"| length {len(k)}")
try:
    r = g.ask("Reply with exactly the single word: pong")
except g.GeminiError as e:
    sys.exit(f"FAIL: {e}")
print("PASS" if "pong" in r.lower() else f"FAIL: unexpected reply {r[:80]!r}", f"(model {g.MODEL}, Gemini Developer API)")
