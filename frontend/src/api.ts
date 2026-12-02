export type Region = {
  id: string
  kind: string
  name: string
  x: number
  y: number
  radius: number
  level_min: number
  level_max: number
  locked: boolean
  deleted: boolean
  rationale: string
  stage: string
}

export type Project = {
  id: string
  name: string
  revision: number
  tier: number
  notes: string[]
  race: {
    race_id: number | null
    name: string
    faction: string
    biome: string
    brief: string
    enemy_notes: string
    destination_city: string
    source: string
    genders: number[]
    name_source: string
    display_male: number | null
    display_female: number | null
  }
  map: {
    mode: string
    map_id: number | null
    map_name: string
    zone_id: number | null
    area_id: number | null
    client_playable: boolean
    client_playable_reason: string
    files: { path: string; format: string; sha256?: string; note?: string; error?: string }[]
  }
  terrain: { width: number; height: number; source: string; note: string }
  layout: {
    status: string
    summary: string
    rejected_reason: string
    regions: Region[]
    roads: { id: string; name: string; points: number[][]; locked: boolean; deleted: boolean; rationale: string }[]
  }
  npcs: {
    id: string
    name: string
    title: string
    role: string
    gender: number
    x: number
    y: number
    level: number
    locked: boolean
    deleted: boolean
    rationale: string
    settlement_id: string
  }[]
  appearances: {
    npc_id: string
    role: string
    gender: number
    outfit: string
    look_bytes: number[]
    extra: number
    verified_on_client: boolean
    rationale: string
    source: string
  }[]
  territories: {
    id: string
    name: string
    category: string
    level_min: number
    level_max: number
    x: number
    y: number
    radius: number
    creature_entry: number | null
    creature_name: string
    reaction: string
    aggro_range: number
    target_count: number
    rationale: string
    locked: boolean
  }[]
  camps: {
    id: string
    name: string
    purpose: string
    archetype: string
    level_min: number
    level_max: number
    population: number
    roles: { role: string; count: number }[]
    rationale: string
    locked: boolean
    deleted: boolean
    x: number
    y: number
  }[]
  spawns: {
    id: string
    category: string
    creature_name: string
    catalog_entry: number | null
    level: number
    x: number
    y: number
    count: number
    reaction: string
    aggro_range: number
    respawn_seconds: number
    camp_id: string
    locked: boolean
    deleted: boolean
    rationale: string
  }[]
  patrols: {
    id: string
    name: string
    kind: string
    points: number[][]
    warnings: string[]
    rationale: string
    locked: boolean
    deleted: boolean
  }[]
  encounters: { id: string; name: string; kind: string; level: number; objective: string; composition: string; success: string; rationale: string }[]
  quests: {
    id: string
    title: string
    chapter: string
    level: number
    min_level: number
    kind: string
    text: string
    objective: string
    completion: string
    starter_npc: string
    prev_quest: string
    required_creature_name: string
    required_count: number
    rationale: string
    locked: boolean
    deleted: boolean
    sort_index: number
  }[]
  props: {
    id: string
    kind: string
    name: string
    x: number
    y: number
    gameobject_entry: number | null
    rationale: string
    locked: boolean
    deleted: boolean
  }[]
  gates: { gate: string; status: string; messages: string[] }[]
  reports: Record<string, unknown>
  import_report: Record<string, unknown>
}

export type RaceRow = {
  race_id: number
  name: string
  source: string
  faction: string
  biome: string
  brief: string
  enemy_notes: string
  destination_city: string
  genders: number[]
  name_source: string
  namespace_warning?: string
}

async function fail(response: Response): Promise<never> {
  const text = await response.text()
  try {
    const data = JSON.parse(text) as { detail?: unknown }
    if (typeof data.detail === "string") throw new Error(data.detail)
  } catch (error) {
    if (error instanceof SyntaxError) {
      throw new Error(text || response.statusText)
    }
    throw error
  }
  throw new Error(text || response.statusText)
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
  })
  if (!response.ok) await fail(response)
  return response.json() as Promise<T>
}

export function upload(path: string, file: File) {
  const body = new FormData()
  body.append("file", file)
  return api<Record<string, unknown>>(path, { method: "POST", body })
}
