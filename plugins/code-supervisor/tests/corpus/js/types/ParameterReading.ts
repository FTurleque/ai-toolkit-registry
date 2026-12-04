// Le `>` d'une fleche ne ferme aucune paire : chaque parametre est lu.
export function subscribe(listener: (value: number) => void, retries: number, delay: number) {
  return listener(retries + delay)
}

export function runLater(callback = () => {}, delay = 0, label = '') {
  if (delay) {
    pause(delay, label)
  }
  callback()
}

export class Emitter {
  on(handler: (event: Event) => Promise<void>, once: boolean) {
    this.handlers.push({ handler, once })
  }
}

export function combine<Value>(merge: (left: Value, right: Value) => Value, seed: Value, items: Value[]) {
  return items.length ? merge(seed, items[0]) : seed
}

// Un `<` de comparaison n'ouvre aucune paire : les parametres suivants ne sont pas fusionnes.
export function clamp(value: number, isLow = value < 1, isHigh = value > 9, label = '') {
  return isLow || isHigh ? label : value
}

export function pageSize(limit = size<10, step = 1 << 4, label = '') {
  return limit ? step : label
}

export function lookup(table: Map<string, Array<(key: string) => number>>, key: string) {
  return table.get(key)
}

// La fleche d'un type fonction ecrit dans un generique ne fait pas de la declaration un appel.
export function register(handlers: Record<string, () => void>, name: string, retries: number, verbose: boolean) {
  attach(handlers, name, retries, verbose)
}
