import { useState, type ReactNode } from "react";
import { Sidebar } from "./Sidebar";
import { Header } from "./Header";
import { ChatLauncher } from "@/components/chatbot/ChatLauncher";

export function AppShell({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);

  return (
    <div className="min-h-screen bg-[var(--bg)]">
      <div className="flex min-h-screen">
        <div className="hidden md:block">
          <Sidebar />
        </div>
        {open ? (
          <div className="fixed inset-0 z-40 md:hidden">
            <button type="button" className="absolute inset-0 bg-black/40" onClick={() => setOpen(false)} aria-label="Close menu" />
            <div className="relative h-full w-72 shadow-xl">
              <Sidebar onNavigate={() => setOpen(false)} />
            </div>
          </div>
        ) : null}
        <div className="flex min-w-0 flex-1 flex-col">
          <Header onMenu={() => setOpen(true)} />
          <main className="flex-1 px-4 py-5 md:px-6 md:py-6">{children}</main>
        </div>
      </div>
      <ChatLauncher />
    </div>
  );
}
