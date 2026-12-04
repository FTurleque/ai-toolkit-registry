// Sans point-virgule : appels et signatures TypeScript.
export function total(lines: number[]): number {
  return round(lines.reduce(add, 0))
}

export function each(visit: (line: string) => void, lines: string[]) {
  lines.forEach(visit)
}

export function isReady(state: unknown): state is Ready
{
  return check(state)
}

export class Journal {
  write(entry: string): void {
    append(entry)
    if (this.full) {
      rotate(this)
    }
  }
}
