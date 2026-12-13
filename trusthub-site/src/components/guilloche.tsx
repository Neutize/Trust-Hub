/** The fine rosette printed on passports and banknotes, drawn as rotated ellipses. */
export function Guilloche() {
  return (
    <svg className="print" viewBox="0 0 400 400" fill="none" stroke="currentColor" strokeWidth="0.7" aria-hidden="true">
      {Array.from({ length: 36 }, (_, i) => (
        <ellipse key={i} cx="200" cy="200" rx="190" ry={i % 2 ? 78 : 118} transform={`rotate(${i * 5} 200 200)`} />
      ))}
    </svg>
  );
}
