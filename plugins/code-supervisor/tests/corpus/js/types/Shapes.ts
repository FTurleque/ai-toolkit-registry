// Declarations de meme forme et sans logique : ce ne sont pas des blocs dupliques.
export interface WarehouseShape {
  code: string
  label: string | null
  open: boolean
  tags: string[]
  owner: string | null
  region: string
}

export interface CarrierShape<Extra = unknown> extends Record<string, Extra> {
  code: string
  label: string | null
  open: boolean
  tags: string[]
  owner: string | null
  region: string
}

export type DepotShape<Extra = unknown> = {
  code: string
  label: string | null
  open: boolean
  tags: string[]
  owner: string | null
  region: string
}

type Alias = string

// De la logique repetee apres des declarations reste signalee.
export function packWarehouse(source: WarehouseShape) {
  const packed = new Map<string, unknown>()
  packed.set('code', source.code.trim())
  packed.set('label', source.label?.toUpperCase())
  packed.set('tags', source.tags.join(','))
  packed.set('owner', source.owner ?? 'nobody')
  packed.set('region', source.region.toLowerCase())
  packed.set('open', Boolean(source.open))
  return packed
}

export function packCarrier(source: CarrierShape) {
  const packed = new Map<string, unknown>()
  packed.set('code', source.code.trim())
  packed.set('label', source.label?.toUpperCase())
  packed.set('tags', source.tags.join(','))
  packed.set('owner', source.owner ?? 'nobody')
  packed.set('region', source.region.toLowerCase())
  packed.set('open', Boolean(source.open))
  return packed
}

// Du code sur la ligne qui ferme un type reste compare.
export interface Marker {} export function labelDepot(source: DepotShape) {
  const label = new Set<string>()
  label.add(source.code.padStart(4))
  label.add(source.region.padEnd(8))
  label.add(String(source.open))
  label.add(source.tags.at(0) ?? '')
  label.add(source.owner?.slice(1) ?? '')
  return label
}

export type Tail = {
  code: string
} export function labelCarrier(source: CarrierShape) {
  const label = new Set<string>()
  label.add(source.code.padStart(4))
  label.add(source.region.padEnd(8))
  label.add(String(source.open))
  label.add(source.tags.at(0) ?? '')
  label.add(source.owner?.slice(1) ?? '')
  return label
}

// Une instruction qui commence par un type n'abrite pas l'objet qui la suit.
type Unit = 0; export const handlers = {
  first(source: DepotShape) {
    const seen = new Array<string>()
    seen.push(source.code.charAt(0))
    seen.push(source.region.charAt(1))
    seen.push(source.tags.join(';'))
    seen.push(String(!source.open))
    seen.push(source.owner?.trimEnd() ?? '')
    return seen
  },
  second(source: DepotShape) {
    const seen = new Array<string>()
    seen.push(source.code.charAt(0))
    seen.push(source.region.charAt(1))
    seen.push(source.tags.join(';'))
    seen.push(String(!source.open))
    seen.push(source.owner?.trimEnd() ?? '')
    return seen
  },
}
