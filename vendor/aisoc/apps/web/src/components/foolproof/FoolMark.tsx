/**
 * FoolMark: the Foolproof glyph. A cogged ring (the clockwork of the gray-fog city), a crescent
 * moon and the single watching dot of The Fool. Uses currentColor so it follows the text colour.
 */
export function FoolMark({ className = 'w-5 h-5', title }: { className?: string; title?: string }) {
  const teeth = Array.from({ length: 10 }, (_, i) => i * 36);
  return (
    <svg
      viewBox="0 0 32 32"
      className={className}
      fill="none"
      stroke="currentColor"
      strokeWidth={1.6}
      strokeLinecap="round"
      strokeLinejoin="round"
      role={title ? 'img' : undefined}
      aria-label={title}
      aria-hidden={title ? undefined : true}
    >
      {teeth.map((deg) => (
        <path key={deg} d="M16 1.6v3" transform={`rotate(${deg} 16 16)`} />
      ))}
      <circle cx="16" cy="16" r="10.2" />
      <path d="M19.6 10.4a6.4 6.4 0 1 0 0 11.2 5.2 5.2 0 0 1 0-11.2z" fill="currentColor" fillOpacity={0.18} />
      <circle cx="19.4" cy="16" r="1.35" fill="currentColor" stroke="none" />
    </svg>
  );
}

export default FoolMark;
