// Original line-art symbols of law and justice, drawn in currentColor so they inherit the gold accent.
type P = { size?: number; className?: string; title?: string };

export function Scales({ size = 28, className, title }: P) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none" stroke="currentColor" strokeWidth="2.2"
      strokeLinecap="round" strokeLinejoin="round" className={className} role={title ? "img" : undefined}
      aria-hidden={title ? undefined : true}>
      {title && <title>{title}</title>}
      <path d="M32 8v46M22 56h20M26 54h12" />
      <circle cx="32" cy="8" r="2.4" fill="currentColor" />
      <path d="M12 16h40M32 12l-20 4M32 12l20 4" />
      <path d="M12 16 5 32M12 16l7 16M52 16l-7 16M52 16l7 16" />
      <path d="M4 32h16a8 6 0 0 1-16 0ZM44 32h16a8 6 0 0 1-16 0Z" />
    </svg>
  );
}

export function Gavel({ size = 28, className, title }: P) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none" stroke="currentColor" strokeWidth="2.2"
      strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden={title ? undefined : true}>
      {title && <title>{title}</title>}
      <g transform="rotate(45 38 20)">
        <rect x="24" y="14" width="28" height="12" rx="2" />
        <path d="M28 14v12M48 14v12" />
      </g>
      <path d="M33.8 24.2 12 46" strokeWidth="4" />
      <path d="M38 50h18v5H38zM33 58h28" />
    </svg>
  );
}

export function Column({ size = 28, className, title }: P) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" fill="none" stroke="currentColor" strokeWidth="2.2"
      strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden={title ? undefined : true}>
      {title && <title>{title}</title>}
      <path d="M8 22 32 8l24 14H8Z" />
      <path d="M10 26h44M14 30v20M24 30v20M34 30v20M44 30v20M50 30v20" />
      <path d="M10 52h44M6 57h52" />
    </svg>
  );
}

export function Shield({ size = 18, className }: P) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden>
      <path d="M12 3 4 6v6c0 4.5 3.4 8 8 9 4.6-1 8-4.5 8-9V6l-8-3Z" />
      <path d="m8.5 12 2.5 2.5 4.5-5" />
    </svg>
  );
}

/** Ornamental divider: rule — scales — rule */
export function Divider() {
  return (
    <div className="divider" aria-hidden>
      <span /><Scales size={22} /><span />
    </div>
  );
}

/** Courthouse façade used as a faint backdrop in the hero */
export function Courthouse({ className }: { className?: string }) {
  const cols = Array.from({ length: 8 }, (_, i) => 60 + i * 60);
  return (
    <svg viewBox="0 0 600 300" className={className} fill="none" stroke="currentColor" strokeWidth="1.2" aria-hidden>
      <path d="M30 90 300 18l270 72H30Z" />
      <path d="M90 82 300 30l210 52" opacity=".5" />
      <path d="M30 98h540M40 108h520" />
      {cols.map((x) => (
        <g key={x}>
          <path d={`M${x - 14} 116h28M${x - 10} 116v150M${x + 10} 116v150M${x - 14} 266h28`} />
          <path d={`M${x - 4} 124v134M${x + 4} 124v134`} opacity=".35" />
        </g>
      ))}
      <path d="M20 272h560M10 282h580M0 292h600" />
    </svg>
  );
}
