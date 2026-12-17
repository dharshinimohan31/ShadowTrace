export function ThreatGlobeFallback() {
  return (
    <div
      className="relative w-24 h-24 flex items-center justify-center"
      aria-label="Holographic threat globe"
    >
      <div className="absolute inset-0 rounded-full bg-[#FF1685]/20 blur-md" />
      <svg
        viewBox="0 0 100 100"
        className="w-24 h-24 text-[#FF5EB5] drop-shadow-[0_0_10px_rgba(255,22,133,0.6)]"
        fill="none"
      >
        <circle cx="50" cy="50" r="38" stroke="currentColor" strokeWidth="1.4" opacity="0.8" />
        <ellipse cx="50" cy="50" rx="18" ry="38" stroke="currentColor" strokeWidth="1" opacity="0.55" />
        <ellipse cx="50" cy="50" rx="38" ry="15" stroke="currentColor" strokeWidth="1" opacity="0.55" />
        <line x1="12" y1="50" x2="88" y2="50" stroke="currentColor" strokeWidth="0.9" opacity="0.45" />
        <ellipse
          cx="50"
          cy="50"
          rx="45"
          ry="16"
          transform="rotate(-22 50 50)"
          stroke="#FF1685"
          strokeWidth="1.4"
          strokeDasharray="6 4"
        />
        <circle cx="34" cy="37" r="2.6" fill="#FF5EB5" />
        <circle cx="67" cy="44" r="2.6" fill="#8A43FF" />
        <circle cx="52" cy="68" r="2.4" fill="#22D3EE" />
      </svg>
    </div>
  );
}
