import { AppShell } from "@/components/layout/AppShell";
import { PageHeader } from "@/components/shared/PageHeader";
import { ChatPanel } from "@/components/chatbot/ChatPanel";

export function AssistantPage() {
  return (
    <AppShell>
      <PageHeader
        title="EcoSense AI"
        description="Environmental assistant grounded in application measurements, hazards, and AQI definitions."
      />
      <div className="overflow-hidden rounded-2xl border border-[var(--line)] bg-[var(--surface)]">
        <ChatPanel />
      </div>
    </AppShell>
  );
}
