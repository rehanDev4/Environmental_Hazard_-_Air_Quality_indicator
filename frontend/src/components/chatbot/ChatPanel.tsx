import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Loader2, Send } from "lucide-react";
import { useSendChat } from "@/hooks/queries";

const SUGGESTIONS = [
  "What is the air quality in Lahore?",
  "Explain the difference between EPA and Punjab AQI.",
  "Is there any environmental hazard near Lahore?",
];

const ASSISTANT_PROSE =
  "chat-md break-words space-y-2.5 text-[13px] leading-relaxed " +
  "[&_p]:m-0 [&_p]:leading-relaxed " +
  "[&_ul]:my-1 [&_ul]:list-disc [&_ul]:space-y-1 [&_ul]:pl-5 " +
  "[&_ol]:my-1 [&_ol]:list-decimal [&_ol]:space-y-1 [&_ol]:pl-5 " +
  "[&_li]:leading-relaxed " +
  "[&_strong]:font-semibold [&_strong]:text-[var(--ink)] " +
  "[&_a]:font-medium [&_a]:text-[var(--brand)] [&_a]:underline [&_a]:underline-offset-2 " +
  "[&_blockquote]:border-l-2 [&_blockquote]:border-[var(--brand)] [&_blockquote]:pl-3 [&_blockquote]:text-[var(--muted)] " +
  "[&_h1]:text-sm [&_h1]:font-semibold [&_h2]:text-sm [&_h2]:font-semibold [&_h3]:text-sm [&_h3]:font-semibold " +
  "[&_code]:rounded [&_code]:bg-black/5 [&_code]:px-1 [&_code]:py-0.5 [&_code]:text-[12px] dark:[&_code]:bg-white/10";

export function ChatPanel({ compact, onClose }: { compact?: boolean; onClose?: () => void }) {
  const [messages, setMessages] = useState<{ role: string; content: string; used_fallback?: boolean }[]>([]);
  const [input, setInput] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const send = useSendChat();

  const submit = async (text: string) => {
    if (!text.trim() || send.isPending) return;
    setMessages((m) => [...m, { role: "user", content: text }]);
    setInput("");
    try {
      const res = await send.mutateAsync({ message: text, conversation_id: conversationId });
      setConversationId(res.conversation_id);
      setMessages((m) => [
        ...m,
        {
          role: "assistant",
          content: res.message.content,
          used_fallback: res.message.used_fallback,
        },
      ]);
    } catch (err: any) {
      setMessages((m) => [...m, { role: "assistant", content: err.message || "Chat failed" }]);
    }
  };

  return (
    <div className={compact ? "flex h-[460px] flex-col" : "flex h-[70vh] flex-col"}>
      <div className="flex items-center justify-between border-b border-[var(--line)] px-4 py-3">
        <div>
          <p className="font-semibold text-[var(--ink)]">EcoSense AI</p>
          <p className="text-xs text-[var(--muted)]">Uses live app context when available</p>
        </div>
        {onClose ? (
          <button type="button" onClick={onClose} className="text-sm text-[var(--muted)]">
            Close
          </button>
        ) : null}
      </div>
      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {!messages.length ? (
          <div className="space-y-2">
            <p className="text-sm text-[var(--muted)]">Try a suggested question:</p>
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => submit(s)}
                className="block w-full rounded-lg border border-[var(--line)] px-3 py-2 text-left text-sm hover:bg-slate-50 dark:hover:bg-slate-900"
              >
                {s}
              </button>
            ))}
          </div>
        ) : null}
        {messages.map((m, i) => (
          <div
            key={i}
            className={`rounded-xl px-3 py-2.5 text-sm ${
              m.role === "user"
                ? "ml-8 bg-[var(--brand)] text-white"
                : "mr-8 border border-[var(--line)] bg-[var(--bg)] text-[var(--ink)]"
            }`}
          >
            {m.role === "assistant" ? (
              <>
                <p className="mb-1.5 text-[10px] font-semibold uppercase tracking-wide text-[var(--muted)]">EcoSense</p>
                <div className={ASSISTANT_PROSE}>
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
                </div>
              </>
            ) : (
              <p className="whitespace-pre-wrap">{m.content}</p>
            )}
            {m.used_fallback ? <p className="mt-1 text-[10px] opacity-70">Non-AI fallback response</p> : null}
          </div>
        ))}
        {send.isPending ? (
          <div className="flex items-center gap-2 text-sm text-[var(--muted)]">
            <Loader2 className="h-4 w-4 animate-spin" /> EcoSense is thinking…
          </div>
        ) : null}
      </div>
      <form
        className="flex gap-2 border-t border-[var(--line)] p-3"
        onSubmit={(e) => {
          e.preventDefault();
          submit(input);
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about air quality or hazards…"
          className="focus-ring flex-1 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-sm"
        />
        <button type="submit" className="focus-ring rounded-lg bg-[var(--brand)] px-3 text-white" disabled={send.isPending}>
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
}
