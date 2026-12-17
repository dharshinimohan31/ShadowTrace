import { Layers } from "lucide-react";
import { NeonCard } from "../components/ui/NeonCard";
import { CyberButton } from "../components/ui/CyberButton";

export function ModulePlaceholderPage({
  title,
  milestone,
  description,
}: {
  title: string;
  milestone: string;
  description: string;
}) {
  return (
    <div className="max-w-4xl mx-auto">
      <NeonCard beveled className="p-8 space-y-4">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-[#FF1685]/40 bg-[#FF1685]/12 text-xs font-heading uppercase tracking-widest text-[#FF5EB5]">
          <Layers className="h-3.5 w-3.5" />
          Scheduled: {milestone}
        </div>
        <h1 className="font-display text-3xl font-bold">{title}</h1>
        <p className="text-sm text-[#A7A1AE] max-w-2xl leading-relaxed">{description}</p>
        <div className="pt-2">
          <CyberButton to="/app/health" variant="outline" size="sm">
            Inspect Live System Health
          </CyberButton>
        </div>
      </NeonCard>
    </div>
  );
}
