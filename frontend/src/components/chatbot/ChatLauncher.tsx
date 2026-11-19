import { useState } from "react";
import { Bot, X } from "lucide-react";
import { ChatPanel } from "./ChatPanel";

export function ChatLauncher() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="focus-ring fixed bottom-5 right-5 z-50 flex h-14 w-14 items-center justify-center rounded-full bg-[var(--brand-dark)] text-white shadow-lg"
        aria-label="Open EcoSense AI"
      >
        {open ? <X className="h-5 w-5" /> : <Bot className="h-5 w-5" />}
      </button>
      {open ? (
        <div className="fixed bottom-24 right-5 z-50 w-[min(100vw-2rem,380px)] overflow-hidden rounded-2xl border border-[var(--line)] bg-[var(--surface)] shadow-2xl">
          <ChatPanel compact onClose={() => setOpen(false)} />
        </div>
      ) : null}
    </>
  );
}
