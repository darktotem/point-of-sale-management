/** A number whose digits roll to their new value. Pass text that is already formatted ("Ksh 1,240.00"). */
export function Odometer({ value }: { value: string }) {
  const chars = [...value]
  return (
    <span className="odo" role="img" aria-label={value}>
      {chars.map((char, index) => {
        // Keyed from the right, so when 99 becomes 100 the existing digits roll instead of re-mounting.
        const key = chars.length - index
        if (!/\d/.test(char)) {
          return (
            <span key={key} aria-hidden="true">
              {char === ' ' ? '\u00a0' : char}
            </span>
          )
        }
        return (
          <span key={key} className="odo-col" style={{ '--d': Number(char) } as React.CSSProperties} aria-hidden="true">
            {Array.from({ length: 10 }, (_, digit) => (
              <span key={digit}>{digit}</span>
            ))}
          </span>
        )
      })}
    </span>
  )
}
