import type { ReactNode } from "react";

interface NeonCardProps {
  children: ReactNode;
  beveled?: boolean;
  className?: string;
}

export function NeonCard({
  children,
  beveled = false,
  className = "",
}: NeonCardProps) {
  return (
    <div
      className={`${
        beveled ? "st-panel-beveled" : "st-panel rounded-xl"
      } relative overflow-hidden ${className}`}
    >
      {children}
    </div>
  );
}
