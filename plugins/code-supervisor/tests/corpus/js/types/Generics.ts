// Les parametres de type separent le nom de la parenthese.
export function firstOf<Item>(items: Item[]): Item | undefined {
  return items[0]
}

export async function loadAll<Result extends { id: string }>(
  keys: string[],
): Promise<Result[]> {
  return fetchMany<Result>(keys)
}

export function describeValue<Value>(value: Value): Value extends string
  ? number
  : boolean {
  return measure(value)
}

export class Repository<Entity> {
  find<Key extends keyof Entity>(
    key: Key,
  ): Entity[Key] extends string
    ? number
    : boolean {
    return this.measure(key)
  }

  private convert<Target = (source: Entity) => string>(target: Target) {
    return target
  }
}

export interface Mapper {
  apply<Output>(input: string): Output
}

// Des appels instancies : aucune declaration.
export function wire(register: Register) {
  register<string>('name', () => {
    return 'argos'
  })
  const pending = new Promise<void>((resolve) => {
    resolve()
  })
  return pending
}

// Le corps suit un type de retour objet, ou une branche objet d'un type conditionnel.
export function createHasher<Input>(build: () => Input): {
  digest: (input: Input) => string
  size: number
} {
  return wrap(build)
}

export function describeShape<Value>(value: Value): Value extends string
  ? { text: Value }
  : { raw: Value } {
  return shape(value)
}

// Signatures sans corps, avec ou sans `;` : ce ne sont pas des fonctions.
export declare function lazy<Item>(factory: () => Promise<{ default: Item }>): Lazy<Item>;
export declare function hasher<Item>(build: (options?: Item) => Item): {
  size: number;
};
export function overload<Item>(item: Item): Item
export function overload<Item>(item: Item, keep: boolean): Item {
  return keep ? item : copy(item)
}

export interface Binder {
  write<Buffer>(buffer: Buffer): Promise<{ written: number }>
}
