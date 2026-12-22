"use client";
import { useState } from "react";
import { api, idemKey } from "@/lib/database/client";
import { Button, Icon, Modal, inputCls } from "@/components/ui/primitives";

/** Header button: jot a video idea in two seconds; the Manager gets it as a task. */
export function IdeaInbox() {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [key, setKey] = useState(idemKey);
  const [busy, setBusy] = useState(false);
  const send = async () => {
    if (text.trim().length < 2 || busy) return;
    setBusy(true);
    const r = await api("/api/ideas", "POST", { text, idempotency_key: key }, "Idea sent to the Manager");
    setBusy(false);
    if (r) {
      setText("");
      setKey(idemKey());
      setOpen(false);
    }
  };
  return (
    <>
      <button onClick={() => setOpen(true)} className="flex h-9 items-center gap-1.5 rounded-lg border border-violet-300/30 bg-violet-400/10 px-2.5 text-xs font-semibold text-violet-100 hover:bg-violet-400/20" data-testid="idea-button" aria-label="New video idea">
        <Icon name="plus" className="h-4 w-4" />
        <span className="hidden sm:inline">Idea</span>
      </button>
      <Modal open={open} onClose={() => setOpen(false)} title="New video idea">
        <div className="space-y-3">
          <textarea
            autoFocus
            rows={5}
            maxLength={2000}
            className={`${inputCls} text-base sm:text-sm`}
            placeholder={"e.g. Why your 20s feel lost\nAngle: compare to a game's tutorial level"}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => (e.metaKey || e.ctrlKey) && e.key === "Enter" && send()}
            aria-label="Idea"
            data-testid="idea-text"
          />
          <p className="text-xs text-slate-400">The first line becomes the title. It lands in your Video library as an idea, and the Manager gets a task to plan it (it starts once AI is switched on).</p>
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setOpen(false)}>Cancel</Button>
            <Button onClick={send} disabled={busy || text.trim().length < 2} data-testid="idea-send">
              <Icon name="send" /> Send to Manager
            </Button>
          </div>
        </div>
      </Modal>
    </>
  );
}
