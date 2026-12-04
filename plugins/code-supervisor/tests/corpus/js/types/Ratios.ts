// Une affirmation de non-nullite precede aussi une division.
export function ratioOfAsserted(total: number | null, count: number): number {
  return total! / count
}
