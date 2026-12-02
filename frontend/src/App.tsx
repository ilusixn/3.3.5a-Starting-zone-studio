import { useEffect, useState } from "react"
import { api, upload, type Project, type RaceRow } from "./api"
import { DEFAULT_LAYERS, MapCanvas } from "./MapCanvas"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle,
} from "@/components/ui/dialog"
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select"

const NAV = [
  ["dashboard", "Dashboard"],
  ["races", "Race library"],
  ["projects", "Project manager"],
  ["import", "Map importer"],
  ["viewer", "Map viewer"],
  ["world", "World designer"],
  ["npcs", "NPC manager"],
  ["looks", "Appearance studio"],
  ["ecology", "Enemy ecology"],
  ["camps", "Camp designer"],
  ["patrols", "Patrol editor"],
  ["encounters", "Encounter designer"],
  ["quests", "Quest designer"],
  ["assets", "Asset manager"],
  ["database", "Database manager"],
  ["export", "Export center"],
  ["validation", "Validation center"],
  ["agents", "AI agent manager"],
  ["settings", "Settings"],
] as const

type Section = (typeof NAV)[number][0]

const AGENTS = [
  "World Architect",
  "Lore Architect",
  "Quest Designer",
  "NPC and Population Designer",
  "Racial Appearance Director",
  "Enemy Ecology & Encounter Director",
  "Technical Engineer",
  "QA Director",
  "World Quality Director",
  "Creative Consistency Director",
]

type Summary = {
  id: string
  name: string
  race_label: string
  race_id: number | null
  faction: string
  map_mode: string
  layout: string
  revision: number
  gates: Record<string, string>
  npcs: number
  quests: number
  camps: number
}

export default function App() {
  const [section, setSection] = useState<Section>("dashboard")
  const [projects, setProjects] = useState<Summary[]>([])
  const [library, setLibrary] = useState<RaceRow[]>([])
  const [project, setProject] = useState<Project | null>(null)
  const [meta, setMeta] = useState<{ biomes: string[]; capitals: Record<string, { name: string }> }>({ biomes: [], capitals: {} })
  const [error, setError] = useState("")
  const [busy, setBusy] = useState("")
  const [layers, setLayers] = useState(DEFAULT_LAYERS)
  const [sql, setSql] = useState("")
  const [jobs, setJobs] = useState<{ id: string; status: string; detail: { log?: string[]; step?: string } }[]>([])
  const [settings, setSettings] = useState<Record<string, unknown>>({})
  const [usage, setUsage] = useState<{ cost_usd: number; prompt_tokens: number; completion_tokens: number } | null>(null)
  const [agentText, setAgentText] = useState("")
  const [raceEdit, setRaceEdit] = useState<RaceRow | null>(null)
  const [filter, setFilter] = useState("")

  async function refresh() {
    const [rows, lib, info, jobRows, pref, spend] = await Promise.all([
      api<Summary[]>("/api/projects"),
      api<{ races: RaceRow[] }>("/api/library"),
      api<{ biomes: string[]; capitals: Record<string, { name: string }> }>("/api/meta"),
      api<typeof jobs>("/api/jobs"),
      api<Record<string, unknown>>("/api/settings"),
      api<{ cost_usd: number; prompt_tokens: number; completion_tokens: number }>("/api/usage"),
    ])
    setProjects(rows)
    setLibrary(lib.races)
    setMeta(info)
    setJobs(jobRows)
    setSettings(pref)
    setUsage(spend)
  }

  useEffect(() => { void refresh().catch((reason: Error) => setError(reason.message)) }, [])

  async function openProject(id: string) {
    const next = await api<Project>(`/api/projects/${id}`)
    setProject(next)
  }

  async function act(label: string, work: () => Promise<void>) {
    setBusy(label)
    setError("")
    try {
      await work()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : String(reason))
    } finally {
      setBusy("")
    }
  }

  async function mutate(path: string, body?: unknown) {
    if (!project) return
    const next = await api<Project>(`/api/projects/${project.id}${path}`, {
      method: "POST",
      body: body === undefined ? "{}" : JSON.stringify(body),
    })
    setProject(next)
    await refresh()
  }

  const needs = !project

  return (
    <div className="min-h-screen md:grid md:grid-cols-[240px_1fr]">
      <aside className="border-b border-border bg-sidebar md:min-h-screen md:border-b-0 md:border-r">
        <div className="px-4 py-5">
          <p className="text-xs tracking-[0.18em] text-muted-foreground uppercase">Wrath 3.3.5a</p>
          <h1 className="text-2xl text-foreground">World Zone Studio</h1>
        </div>
        <div className="px-3 pb-3 md:hidden">
          <Select value={section} onValueChange={(value) => setSection(value as Section)}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              {NAV.map(([id, label]) => <SelectItem key={id} value={id}>{label}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <nav className="hidden flex-col gap-0.5 px-2 pb-6 md:flex">
          {NAV.map(([id, label]) => (
            <button
              key={id}
              className={`rounded-md px-3 py-1.5 text-left text-sm ${section === id ? "bg-sidebar-accent text-foreground" : "text-muted-foreground hover:text-foreground"}`}
              onClick={() => setSection(id)}
            >
              {label}
            </button>
          ))}
        </nav>
      </aside>
      <main className="px-4 py-5 md:px-8">
        {error && <p className="mb-4 rounded-md border border-destructive/50 bg-destructive/10 px-3 py-2 text-sm text-destructive">{error}</p>}
        {busy && <p className="mb-4 text-sm text-muted-foreground">{busy}</p>}
        {project && section !== "dashboard" && section !== "races" && section !== "settings" && (
          <p className="mb-4 text-sm text-muted-foreground">
            {project.name} · revision {project.revision} · {project.race.name} ({project.race.source} {project.race.race_id}) · layout {project.layout.status}
          </p>
        )}
        {section === "dashboard" && (
          <Dashboard projects={projects} jobs={jobs} onOpen={(id) => void act("Opening project", async () => { await openProject(id); setSection("world") })} onJobs={() => void act("Updating jobs", refresh)} />
        )}
        {section === "races" && (
          <Races rows={library.filter((row) => `${row.name} ${row.race_id} ${row.source}`.toLowerCase().includes(filter.toLowerCase()))} filter={filter} setFilter={setFilter} onEdit={setRaceEdit} />
        )}
        {section === "projects" && (
          <Projects library={library} meta={meta} project={project} onCreate={(body) => void act("Creating project", async () => {
            const created = await api<Project>("/api/projects", { method: "POST", body: JSON.stringify(body) })
            setProject(created)
            await refresh()
          })} onOpen={(id) => void act("Opening", () => openProject(id))} />
        )}
        {needs && section !== "dashboard" && section !== "races" && section !== "projects" && section !== "settings" && section !== "agents" && (
          <p>Open a project from the dashboard, or create one in the project manager.</p>
        )}
        {project && section === "import" && <Importer project={project} onDone={(report) => { setProject({ ...project, import_report: report }); void refresh() }} run={act} />}
        {project && section === "viewer" && <Viewer project={project} layers={layers} setLayers={setLayers} />}
        {project && section === "world" && (
          <World project={project} layers={layers} setLayers={setLayers} run={act} mutate={mutate} />
        )}
        {project && section === "npcs" && <NpcPage project={project} run={act} mutate={mutate} />}
        {project && section === "looks" && <Looks project={project} run={act} mutate={mutate} />}
        {project && section === "ecology" && <Ecology project={project} run={act} mutate={mutate} />}
        {project && section === "camps" && <Camps project={project} run={act} />}
        {project && section === "patrols" && <Patrols project={project} run={act} mutate={mutate} />}
        {project && section === "encounters" && <Encounters project={project} />}
        {project && section === "quests" && <Quests project={project} run={act} mutate={mutate} />}
        {project && section === "assets" && <Assets project={project} run={act} mutate={mutate} />}
        {project && section === "database" && <Database sql={sql} load={() => void act("Building SQL preview", async () => {
          const preview = await api<{ preview: string }>(`/api/projects/${project.id}/sql-preview`)
          setSql(preview.preview)
        })} />}
        {project && section === "export" && <ExportCenter project={project} run={act} mutate={mutate} />}
        {project && section === "validation" && <Validation project={project} run={act} mutate={mutate} />}
        {section === "agents" && <Agents project={project} settings={settings} text={agentText} setText={setAgentText} run={act} onSaved={refresh} />}
        {section === "settings" && <SettingsPane settings={settings} usage={usage} run={act} onSaved={refresh} />}
      </main>
      <Dialog open={raceEdit !== null} onOpenChange={(open) => { if (!open) setRaceEdit(null) }}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit {raceEdit?.name}</DialogTitle>
            <DialogDescription>{raceEdit?.namespace_warning || "Saved into the race library. Existing projects keep the copy they were created with until you edit them."}</DialogDescription>
          </DialogHeader>
          {raceEdit && <RaceForm race={raceEdit} biomes={meta.biomes} capitals={Object.keys(meta.capitals)} onChange={setRaceEdit} />}
          <DialogFooter>
            <Button onClick={() => void act("Saving race", async () => {
              if (!raceEdit) return
              await api("/api/library", { method: "PATCH", body: JSON.stringify(raceEdit) })
              setRaceEdit(null)
              await refresh()
            })}>Save race</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

function Dashboard({ projects, jobs, onOpen, onJobs }: {
  projects: Summary[]
  jobs: { id: string; status: string; detail: { log?: string[]; step?: string } }[]
  onOpen: (id: string) => void
  onJobs: () => void
}) {
  return (
    <div className="space-y-6">
      <header>
        <h2 className="text-3xl">Race production</h2>
        <p className="mt-1 max-w-2xl text-sm text-muted-foreground">Each race keeps its own project. A card is not finished because SQL exists. The in-game gate stays open until you record a playtest.</p>
      </header>
      {projects.length === 0 && <p>No projects yet. Create one from a library race. Dev Menu ids and RaceGuide allocation ids are listed separately and are not the same numbers.</p>}
      <div className="grid gap-3 md:grid-cols-2">
        {projects.map((row) => {
          const failed = Object.values(row.gates).filter((status) => status === "failed").length
          const open = Object.values(row.gates).filter((status) => status === "warning" || status === "manual_review" || status === "not_started").length
          return (
            <button key={row.id} onClick={() => onOpen(row.id)} className="rounded-lg border border-border bg-card p-4 text-left">
              <div className="flex items-baseline justify-between gap-3">
                <span className="text-lg">{row.name}</span>
                <span className="text-xs text-muted-foreground">rev {row.revision}</span>
              </div>
              <p className="mt-1 text-sm text-muted-foreground">{row.race_label || "Unnamed race"} · id {row.race_id ?? "—"} · {row.faction} · {row.map_mode}</p>
              <p className="mt-2 text-sm">Layout {row.layout}. {row.npcs} people, {row.quests} quests, {row.camps} camps. {failed} failed gates, {open} still open.</p>
            </button>
          )
        })}
      </div>
      <section>
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-xl">Batch jobs</h2>
          <Button variant="outline" onClick={() => void onJobs()}>Refresh</Button>
        </div>
        {jobs.length === 0 && <p className="text-sm text-muted-foreground">No batch is queued. Start one from the project manager after the projects exist.</p>}
        {jobs.map((job) => (
          <article key={job.id} className="mb-2 rounded-lg border border-border p-3 text-sm">
            <p>{job.id} · {job.status} · next step {job.detail.step}</p>
            <p className="mt-1 text-muted-foreground">{(job.detail.log || []).slice(-3).join(" · ")}</p>
            <div className="mt-2 flex gap-2">
              <Button size="sm" onClick={async () => { await api(`/api/jobs/${job.id}/step`, { method: "POST" }); onJobs() }}>Step</Button>
              <Button size="sm" variant="outline" onClick={async () => { await api(`/api/jobs/${job.id}/pause`, { method: "POST" }); onJobs() }}>Pause</Button>
              <Button size="sm" variant="outline" onClick={async () => { await api(`/api/jobs/${job.id}/resume`, { method: "POST" }); onJobs() }}>Resume</Button>
              <Button size="sm" variant="destructive" onClick={async () => { await api(`/api/jobs/${job.id}/cancel`, { method: "POST" }); onJobs() }}>Cancel</Button>
            </div>
          </article>
        ))}
      </section>
    </div>
  )
}

function Races({ rows, filter, setFilter, onEdit }: {
  rows: RaceRow[]
  filter: string
  setFilter: (value: string) => void
  onEdit: (race: RaceRow) => void
}) {
  return (
    <div>
      <h2 className="text-3xl">Race library</h2>
      <p className="mt-1 mb-3 max-w-2xl text-sm text-muted-foreground">Dev Menu adapter rows have no names in the Lua file, so they start as “Dev Menu race N”. RaceGuide slugs are a historical allocation and are not ChrRaces ids. Do not treat the two lists as one namespace.</p>
      <Input value={filter} onChange={(event) => setFilter(event.target.value)} placeholder="Filter by name, id, or source" className="mb-3 max-w-md" />
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="text-muted-foreground"><tr><th>Id</th><th>Name</th><th>Source</th><th>Faction</th><th></th></tr></thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${row.source}-${row.race_id}-${row.name}`} className="border-t border-border">
                <td className="py-2 pr-3">{row.race_id}</td>
                <td className="pr-3">{row.name}</td>
                <td className="pr-3">{row.source}</td>
                <td className="pr-3">{row.faction}</td>
                <td><Button size="sm" variant="outline" onClick={() => onEdit(row)}>Edit</Button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function RaceForm({ race, biomes, capitals, onChange }: { race: RaceRow; biomes: string[]; capitals: string[]; onChange: (race: RaceRow) => void }) {
  return (
    <div className="grid gap-3">
      <Label>Name<Input value={race.name} onChange={(event) => onChange({ ...race, name: event.target.value })} /></Label>
      <Label>Brief<Textarea value={race.brief} onChange={(event) => onChange({ ...race, brief: event.target.value })} /></Label>
      <Label>Enemy notes<Textarea value={race.enemy_notes} onChange={(event) => onChange({ ...race, enemy_notes: event.target.value })} /></Label>
      <Label>Biome
        <Select value={race.biome} onValueChange={(value) => onChange({ ...race, biome: value })}>
          <SelectTrigger><SelectValue /></SelectTrigger>
          <SelectContent>{biomes.map((biome) => <SelectItem key={biome} value={biome}>{biome}</SelectItem>)}</SelectContent>
        </Select>
      </Label>
      <Label>Faction
        <Select value={race.faction} onValueChange={(value) => onChange({ ...race, faction: value })}>
          <SelectTrigger><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="alliance">alliance</SelectItem>
            <SelectItem value="horde">horde</SelectItem>
            <SelectItem value="neutral">neutral</SelectItem>
          </SelectContent>
        </Select>
      </Label>
      <Label>Destination
        <Select value={race.destination_city || "orgrimmar"} onValueChange={(value) => onChange({ ...race, destination_city: value })}>
          <SelectTrigger><SelectValue /></SelectTrigger>
          <SelectContent>{capitals.map((city) => <SelectItem key={city} value={city}>{city}</SelectItem>)}</SelectContent>
        </Select>
      </Label>
    </div>
  )
}

function Projects({ library, meta, project, onCreate, onOpen }: {
  library: RaceRow[]
  meta: { biomes: string[]; capitals: Record<string, { name: string }> }
  project: Project | null
  onCreate: (body: Record<string, unknown>) => void
  onOpen: (id: string) => void
}) {
  const [form, setForm] = useState({
    name: "",
    race_id: library[0]?.race_id ?? 75,
    source: library[0]?.source ?? "devmenu-adapter",
    faction: "horde",
    biome: "coastal",
    brief: "",
    enemy_notes: "",
    destination_city: "orgrimmar",
    map_mode: "new",
    map_id: "",
    map_name: "",
    zone_id: "",
    tier: 3,
  })
  const [snaps, setSnaps] = useState<{ id: string; label: string; revision: number }[]>([])
  const [batch, setBatch] = useState("")
  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <form className="space-y-3" onSubmit={(event) => {
        event.preventDefault()
        onCreate({
          ...form,
          race_id: Number(form.race_id),
          map_id: form.map_id ? Number(form.map_id) : null,
          zone_id: form.zone_id ? Number(form.zone_id) : null,
          tier: form.map_mode === "existing" ? 1 : form.map_mode === "redesign" ? 2 : 3,
        })
      }}>
        <h2 className="text-3xl">New project</h2>
        <Label>Project name<Input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required /></Label>
        <Label>Race
          <Select value={`${form.source}:${form.race_id}`} onValueChange={(value) => {
            const [source, id] = value.split(":")
            const race = library.find((row) => row.source === source && String(row.race_id) === id)
            setForm({ ...form, source, race_id: Number(id), faction: race?.faction || form.faction, biome: race?.biome || form.biome, brief: race?.brief || "", enemy_notes: race?.enemy_notes || "", destination_city: race?.destination_city || form.destination_city })
          }}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              {library.map((row) => <SelectItem key={`${row.source}-${row.race_id}-${row.name}`} value={`${row.source}:${row.race_id}`}>{row.name} · {row.race_id} · {row.source}</SelectItem>)}
            </SelectContent>
          </Select>
        </Label>
        <Label>Story brief<Textarea value={form.brief} onChange={(event) => setForm({ ...form, brief: event.target.value })} placeholder="Who lives here, what they want, and who is pressing on them." /></Label>
        <Label>Enemy notes<Textarea value={form.enemy_notes} onChange={(event) => setForm({ ...form, enemy_notes: event.target.value })} placeholder="Words that appear in the creature names you will import." /></Label>
        <Label>Map mode
          <Select value={form.map_mode} onValueChange={(value) => setForm({ ...form, map_mode: value })}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="existing">Tier 1 · existing map</SelectItem>
              <SelectItem value="redesign">Tier 2 · redesign</SelectItem>
              <SelectItem value="new">Tier 3 · new structural map</SelectItem>
            </SelectContent>
          </Select>
        </Label>
        <div className="grid grid-cols-2 gap-2">
          <Label>Map id<Input value={form.map_id} onChange={(event) => setForm({ ...form, map_id: event.target.value })} placeholder="numeric, not a folder name" /></Label>
          <Label>Zone id<Input value={form.zone_id} onChange={(event) => setForm({ ...form, zone_id: event.target.value })} /></Label>
        </div>
        <Label>Map directory name<Input value={form.map_name} onChange={(event) => setForm({ ...form, map_name: event.target.value })} /></Label>
        <Label>Destination
          <Select value={form.destination_city} onValueChange={(value) => setForm({ ...form, destination_city: value })}>
            <SelectTrigger><SelectValue /></SelectTrigger>
            <SelectContent>{Object.entries(meta.capitals).map(([key, city]) => <SelectItem key={key} value={key}>{city.name}</SelectItem>)}</SelectContent>
          </Select>
        </Label>
        <Button type="submit">Create project</Button>
      </form>
      <div className="space-y-3">
        <h2 className="text-xl">Snapshots</h2>
        {!project && <p className="text-sm text-muted-foreground">Open a project to snapshot or roll it back.</p>}
        {project && (
          <>
            <Button variant="outline" onClick={async () => {
              await api(`/api/projects/${project.id}/snapshot?label=manual`, { method: "POST" })
              setSnaps(await api(`/api/projects/${project.id}/snapshots`))
            }}>Snapshot current revision</Button>
            <Button variant="outline" className="ml-2" onClick={async () => setSnaps(await api(`/api/projects/${project.id}/snapshots`))}>Load snapshots</Button>
            <ul className="mt-3 space-y-2 text-sm">
              {snaps.map((snap) => (
                <li key={snap.id} className="flex items-center justify-between gap-2">
                  <span>{snap.label} · rev {snap.revision}</span>
                  <Button size="sm" variant="outline" onClick={async () => {
                    await api(`/api/projects/${project.id}/rollback/${snap.id}`, { method: "POST" })
                    onOpen(project.id)
                  }}>Restore</Button>
                </li>
              ))}
            </ul>
            <Label>Batch project ids, comma separated
              <Input value={batch} onChange={(event) => setBatch(event.target.value)} placeholder={project.id} />
            </Label>
            <Button onClick={async () => {
              const ids = (batch || project.id).split(",").map((item) => item.trim()).filter(Boolean)
              await api("/api/jobs", { method: "POST", body: JSON.stringify(ids) })
            }}>Queue batch</Button>
            <p className="text-sm text-muted-foreground">A batch pauses when a layout is not approved. Step it from the dashboard. It does not approve a world for you.</p>
          </>
        )}
      </div>
    </div>
  )
}

function Importer({ project, onDone, run }: { project: Project; onDone: (report: Record<string, unknown>) => void; run: (label: string, work: () => Promise<void>) => Promise<void> }) {
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">Map importer</h2>
      <p className="max-w-2xl text-sm text-muted-foreground">Upload ADT, WDT, WDL, DBC, SQL, images, or anything else. Unknown files stay in the report. An MPQ is recognized and not extracted. Originals are copied into the project folder.</p>
      <Input type="file" multiple onChange={(event) => {
        const files = Array.from(event.target.files || [])
        void run("Importing", async () => {
          let last: Record<string, unknown> = {}
          for (const file of files) last = await upload(`/api/projects/${project.id}/import`, file)
          onDone(last)
        })
      }} />
      <pre className="max-h-96 overflow-auto rounded-lg border border-border bg-card p-3 text-xs">{JSON.stringify(project.import_report, null, 2)}</pre>
    </div>
  )
}

function Viewer({ project, layers, setLayers }: { project: Project; layers: typeof DEFAULT_LAYERS; setLayers: (layers: typeof DEFAULT_LAYERS) => void }) {
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">Map viewer</h2>
      <LayerToggles layers={layers} setLayers={setLayers} />
      {project.layout.regions.length === 0 ? <p>Propose a layout in the world designer. The viewer draws that plan, not a client render.</p> : (
        <MapCanvas project={project} layers={layers} editable={false} onMoveRegion={() => undefined} />
      )}
      <p className="text-sm text-muted-foreground">{project.terrain.note || "No terrain note yet."} Source: {project.terrain.source || "none"}.</p>
    </div>
  )
}

function World({ project, layers, setLayers, run, mutate }: {
  project: Project
  layers: typeof DEFAULT_LAYERS
  setLayers: (layers: typeof DEFAULT_LAYERS) => void
  run: (label: string, work: () => Promise<void>) => Promise<void>
  mutate: (path: string, body?: unknown) => Promise<void>
}) {
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">World designer</h2>
      <p className="max-w-2xl text-sm text-muted-foreground">{project.layout.summary || "No proposal yet. Terrain is synthesized when you ask for a proposal, unless an ADT import already filled the height grid."}</p>
      <div className="flex flex-wrap gap-2">
        <Button onClick={() => void run("Proposing layout", () => mutate("/propose"))}>Propose layout</Button>
        <Button variant="outline" onClick={() => void run("Approving", () => mutate("/layout", { status: "approved" }))}>Approve</Button>
        <Button variant="outline" onClick={() => void run("Rejecting", () => mutate("/layout", { status: "rejected", reason: "Rejected from the designer." }))}>Reject</Button>
      </div>
      {project.layout.status === "rejected" && <p className="text-sm">Rejected. Propose again to replace an unlocked layout.</p>}
      <LayerToggles layers={layers} setLayers={setLayers} />
      {project.layout.regions.length > 0 && (
        <MapCanvas project={project} layers={layers} editable onMoveRegion={(id, x, y) => void run("Moving region", () => mutate("/layout", { regions: [{ id, x, y }] }))} />
      )}
      <ul className="space-y-2 text-sm">
        {project.layout.regions.filter((region) => !region.deleted).map((region) => (
          <li key={region.id} className="rounded-md border border-border p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <strong>{region.name}</strong>
              <span className="text-muted-foreground">{region.kind} · levels {region.level_min}–{region.level_max} · {region.locked ? "locked" : "unlocked"}</span>
            </div>
            <p className="mt-1 text-muted-foreground">{region.rationale}</p>
            <Button size="sm" variant="outline" className="mt-2" onClick={() => void run("Locking region", () => mutate("/layout", { regions: [{ id: region.id, locked: !region.locked }] }))}>{region.locked ? "Unlock" : "Lock"}</Button>
          </li>
        ))}
      </ul>
    </div>
  )
}

function NpcPage({ project, run, mutate }: { project: Project; run: (label: string, work: () => Promise<void>) => Promise<void>; mutate: (path: string, body?: unknown) => Promise<void> }) {
  const rows = project.npcs.filter((npc) => !npc.deleted)
  return (
    <div>
      <h2 className="text-3xl">NPC manager</h2>
      <p className="my-2 max-w-2xl text-sm text-muted-foreground">People are placed after the layout is approved. Locked rows stay when you generate again. Names are generated placeholders, not NameGen.dbc.</p>
      <Button onClick={() => void run("Generating population", () => mutate("/population"))}>Generate population</Button>
      <div className="mt-3 overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="text-muted-foreground"><tr><th>Name</th><th>Role</th><th>Place</th><th></th></tr></thead>
          <tbody>
            {rows.map((npc) => (
              <tr key={npc.id} className="border-t border-border">
                <td className="py-2">{npc.name}<div className="text-xs text-muted-foreground">{npc.title}</div></td>
                <td>{npc.role}</td>
                <td>{npc.settlement_id}</td>
                <td className="space-x-2">
                  <Button size="sm" variant="outline" onClick={() => void run("Lock", () => mutate(`/lock/npc/${npc.id}?locked=${!npc.locked}`))}>{npc.locked ? "Unlock" : "Lock"}</Button>
                  <Button size="sm" variant="outline" onClick={() => void run("Removing", async () => { await api(`/api/projects/${project.id}/npc/${npc.id}`, { method: "DELETE" }); await mutate("/validate") })}>Remove</Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length === 0 && <p className="mt-3 text-sm">No population yet.</p>}
    </div>
  )
}

function Looks({ project, run, mutate }: { project: Project; run: (label: string, work: () => Promise<void>) => Promise<void>; mutate: (path: string, body?: unknown) => Promise<void> }) {
  return (
    <div>
      <h2 className="text-3xl">Appearance studio</h2>
      <p className="my-2 max-w-2xl text-sm text-muted-foreground">Looks use the Dev Menu adapter for this exact race id, or imported CharSections. Armor stays empty because no item id is invented. Nothing here has been shown on a stock 12340 client.</p>
      <Button onClick={() => void run("Encoding looks", () => mutate("/appearances"))}>Generate looks</Button>
      <ul className="mt-3 space-y-2 text-sm">
        {project.appearances.map((look) => (
          <li key={look.npc_id} className="rounded-md border border-border p-3">
            <p>{look.npc_id} · {look.role} · gender {look.gender} · {look.source}</p>
            <p className="font-mono text-xs">{look.outfit}</p>
            <p className="text-muted-foreground">{look.rationale}</p>
          </li>
        ))}
      </ul>
    </div>
  )
}

function Ecology({ project, run, mutate }: { project: Project; run: (label: string, work: () => Promise<void>) => Promise<void>; mutate: (path: string, body?: unknown) => Promise<void> }) {
  const report = project.reports.ecology as { pull_warnings?: { message: string }[]; note?: string; unbound?: number } | undefined
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">Enemy ecology</h2>
      <p className="max-w-2xl text-sm text-muted-foreground">A creature is bound only when its catalog name contains a word from your brief or enemy notes. Import creatures in the asset manager first. Wildlife is placed before the hostile camps.</p>
      <Button onClick={() => void run("Designing ecology", () => mutate("/ecology"))}>Design ecology</Button>
      {report?.note && <p className="text-sm text-muted-foreground">{report.note} Unbound territories: {report.unbound ?? 0}.</p>}
      {project.territories.map((territory) => (
        <article key={territory.id} className="rounded-md border border-border p-3 text-sm">
          <strong>{territory.name}</strong>
          <p>{territory.category} · levels {territory.level_min}–{territory.level_max} · {territory.creature_entry ? `${territory.creature_name} (${territory.creature_entry})` : "unbound"} · aggro {territory.aggro_range || "unknown"}</p>
          <p className="text-muted-foreground">{territory.rationale}</p>
        </article>
      ))}
      {(report?.pull_warnings || []).map((warning) => <p key={warning.message} className="text-sm text-destructive">{warning.message}</p>)}
    </div>
  )
}

function Camps({ project, run }: { project: Project; run: (label: string, work: () => Promise<void>) => Promise<void> }) {
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">Camp designer</h2>
      {project.camps.filter((camp) => !camp.deleted).map((camp) => (
        <article key={camp.id} className="rounded-md border border-border p-3 text-sm">
          <strong>{camp.name}</strong> · {camp.archetype} · {camp.population} occupants · levels {camp.level_min}–{camp.level_max}
          <p>{camp.purpose}</p>
          <p className="text-muted-foreground">{camp.roles.map((role) => `${role.count} ${role.role}`).join(", ")}</p>
          <Label className="mt-2">Purpose
            <Input defaultValue={camp.purpose} onBlur={(event) => void run("Saving camp", () => api(`/api/projects/${project.id}/object`, { method: "POST", body: JSON.stringify({ kind: "camp", id: camp.id, fields: { purpose: event.target.value } }) }))} />
          </Label>
        </article>
      ))}
      {project.camps.length === 0 && <p>Design the ecology after approving the layout.</p>}
    </div>
  )
}

function Patrols({ project, run, mutate }: { project: Project; run: (label: string, work: () => Promise<void>) => Promise<void>; mutate: (path: string, body?: unknown) => Promise<void> }) {
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">Patrol editor</h2>
      <Button variant="outline" onClick={() => void run("Regenerating unlocked ecology", () => mutate("/ecology"))}>Regenerate unlocked ecology</Button>
      {project.patrols.filter((patrol) => !patrol.deleted).map((patrol) => (
        <article key={patrol.id} className="rounded-md border border-border p-3 text-sm">
          <strong>{patrol.name}</strong> · {patrol.kind} · {patrol.points.length} points
          <p className="text-muted-foreground">{patrol.rationale}</p>
          {patrol.warnings.map((warning) => <p key={warning} className="text-destructive">{warning}</p>)}
          <p className="font-mono text-xs">{patrol.points.map((point) => point.join(",")).join(" · ")}</p>
        </article>
      ))}
    </div>
  )
}

function Encounters({ project }: { project: Project }) {
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">Encounter designer</h2>
      {project.encounters.map((encounter) => (
        <article key={encounter.id} className="rounded-md border border-border p-3 text-sm">
          <strong>{encounter.name}</strong> · {encounter.kind} · level {encounter.level}
          <p>{encounter.objective}</p>
          <p className="text-muted-foreground">{encounter.composition} {encounter.success}</p>
        </article>
      ))}
      {project.encounters.length === 0 && <p>Encounters are written with the ecology pass.</p>}
    </div>
  )
}

function Quests({ project, run, mutate }: { project: Project; run: (label: string, work: () => Promise<void>) => Promise<void>; mutate: (path: string, body?: unknown) => Promise<void> }) {
  const rows = project.quests.filter((quest) => !quest.deleted).sort((a, b) => a.sort_index - b.sort_index)
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">Quest designer</h2>
      <p className="max-w-2xl text-sm text-muted-foreground">The chain is built from your brief and the people already placed. Kill objectives use a bound catalog creature. Item and explore objectives are not invented.</p>
      <Button onClick={() => void run("Writing the campaign", () => mutate("/quests"))}>Generate campaign</Button>
      {rows.map((quest) => (
        <article key={quest.id} className="rounded-md border border-border p-3 text-sm">
          <p className="text-muted-foreground">{quest.chapter} · level {quest.level} · {quest.kind}</p>
          <Label>Title<Input defaultValue={quest.title} onBlur={(event) => void run("Saving quest", () => api(`/api/projects/${project.id}/object`, { method: "POST", body: JSON.stringify({ kind: "quest", id: quest.id, fields: { title: event.target.value } }) }))} /></Label>
          <p className="mt-2">{quest.objective}</p>
          <p className="text-muted-foreground">{quest.text}</p>
          {quest.required_count > 0 && <p>Kill {quest.required_count} {quest.required_creature_name}.</p>}
        </article>
      ))}
    </div>
  )
}

function Assets({ project, run, mutate }: { project: Project; run: (label: string, work: () => Promise<void>) => Promise<void>; mutate: (path: string, body?: unknown) => Promise<void> }) {
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">Asset manager</h2>
      <p className="max-w-2xl text-sm text-muted-foreground">Props are placement notes. They have no gameobject id until you assign one that already exists. Creature CSV columns: entry,name,minlevel,maxlevel,detection_range,reaction,biome.</p>
      <Button onClick={() => void run("Placing props", () => mutate("/props"))}>Place vegetation and buildings</Button>
      <Label>Creature catalog CSV<Input type="file" accept=".csv" onChange={(event) => {
        const file = event.target.files?.[0]
        if (!file) return
        void run("Importing catalog", () => upload("/api/catalog/csv", file).then(() => undefined))
      }} /></Label>
      <ul className="space-y-1 text-sm">
        {project.props.filter((prop) => !prop.deleted).map((prop) => (
          <li key={prop.id}>{prop.kind}: {prop.name} {prop.gameobject_entry === null ? "(no entry)" : `#${prop.gameobject_entry}`} — {prop.rationale}</li>
        ))}
      </ul>
    </div>
  )
}

function Database({ sql, load }: { sql: string; load: () => void }) {
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">Database manager</h2>
      <p className="max-w-2xl text-sm text-muted-foreground">Preview uses AzerothCore column names. It does not connect to a database and it does not apply itself. TrinityCore 3.3.5 is refused because its creature model columns differ.</p>
      <Button onClick={load}>Preview SQL</Button>
      {sql && <pre className="max-h-[60vh] overflow-auto rounded-lg border border-border bg-card p-3 text-xs">{sql}</pre>}
    </div>
  )
}

function ExportCenter({ project, run, mutate }: { project: Project; run: (label: string, work: () => Promise<void>) => Promise<void>; mutate: (path: string, body?: unknown) => Promise<void> }) {
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">Export center</h2>
      <p className="max-w-2xl text-sm text-muted-foreground">{project.map.client_playable_reason} Server SQL and the structural client folder are separate. Apply world.sql on a copy of the world database. rollback.sql deletes only the ids that file inserted.</p>
      <Button onClick={() => void run("Exporting", () => mutate("/export"))}>Write export</Button>
      <div className="flex flex-wrap gap-2">
        {["world.sql", "rollback.sql", "manifest.json", "EXPORT.txt"].map((name) => (
          <a key={name} className="rounded-md border border-border px-3 py-1.5 text-sm" href={`/api/projects/${project.id}/export/${name}`}>{name}</a>
        ))}
      </div>
    </div>
  )
}

function Validation({ project, run, mutate }: { project: Project; run: (label: string, work: () => Promise<void>) => Promise<void>; mutate: (path: string, body?: unknown) => Promise<void> }) {
  const [note, setNote] = useState("")
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">Validation center</h2>
      <Button onClick={() => void run("Running gates", () => mutate("/validate"))}>Run gates</Button>
      {project.gates.map((gate) => (
        <article key={gate.gate} className="rounded-md border border-border p-3 text-sm">
          <strong>{gate.gate.split("_").join(" ")}</strong> · {gate.status}
          {gate.messages.map((message) => <p key={message} className="text-muted-foreground">{message}</p>)}
        </article>
      ))}
      <Label>In-game test note
        <Textarea value={note} onChange={(event) => setNote(event.target.value)} placeholder="What you played, and what broke. This does not mark the zone playable." />
      </Label>
      <Button variant="outline" onClick={() => void run("Saving test note", async () => {
        await api(`/api/projects/${project.id}/test-log`, { method: "POST", body: JSON.stringify({ note }) })
        setNote("")
        await mutate("/validate")
      })}>Save test note</Button>
      {project.notes.map((line) => <p key={line} className="text-sm">{line}</p>)}
    </div>
  )
}

function Agents({ project, settings, text, setText, run, onSaved }: {
  project: Project | null
  settings: Record<string, unknown>
  text: string
  setText: (value: string) => void
  run: (label: string, work: () => Promise<void>) => Promise<void>
  onSaved: () => Promise<void>
}) {
  const agents = (settings.agents as Record<string, string>) || {}
  const [provider, setProvider] = useState("anthropic")
  return (
    <div className="space-y-3">
      <h2 className="text-3xl">AI agent manager</h2>
      <p className="max-w-2xl text-sm text-muted-foreground">Layout, population, enemies and quests are produced by the deterministic designers. A model call happens only when you press Run, a key is stored, and a model name is set. The call receives that agent's report, not the whole project.</p>
      {AGENTS.map((agent) => (
        <Label key={agent}>{agent}
          <Input defaultValue={agents[agent] || ""} onBlur={(event) => void run("Saving model", async () => {
            await api("/api/settings", { method: "PUT", body: JSON.stringify({ agents: { ...agents, [agent]: event.target.value } }) })
            await onSaved()
          })} placeholder={provider === "anthropic" ? "claude-sonnet-4-5" : "grok-4"} />
        </Label>
      ))}
      <Label>Provider
        <Select value={provider} onValueChange={setProvider}>
          <SelectTrigger><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="anthropic">Anthropic</SelectItem>
            <SelectItem value="xai">xAI</SelectItem>
          </SelectContent>
        </Select>
      </Label>
      <div className="flex flex-wrap gap-2">
        {AGENTS.map((agent) => (
          <Button key={agent} size="sm" variant="outline" disabled={!project} onClick={() => void run(agent, async () => {
            if (!project) return
            const result = await api<{ text: string }>("/api/agents/run", { method: "POST", body: JSON.stringify({ project_id: project.id, agent, provider }) })
            setText(result.text)
          })}>{agent}</Button>
        ))}
      </div>
      {text && <pre className="max-h-80 overflow-auto rounded-lg border border-border bg-card p-3 text-sm whitespace-pre-wrap">{text}</pre>}
    </div>
  )
}

function SettingsPane({ settings, usage, run, onSaved }: {
  settings: Record<string, unknown>
  usage: { cost_usd: number; prompt_tokens: number; completion_tokens: number } | null
  run: (label: string, work: () => Promise<void>) => Promise<void>
  onSaved: () => Promise<void>
}) {
  const secrets = (settings.secrets as Record<string, boolean>) || {}
  return (
    <div className="max-w-xl space-y-3">
      <h2 className="text-3xl">Settings</h2>
      <p className="text-sm text-muted-foreground">The desktop shell is the browser app served by FastAPI. Tauri is not built in this environment because Rust is not installed. Keys stay in a mode-600 file and are never returned by the API.</p>
      <Label>Core
        <Select value={String(settings.core || "azerothcore")} onValueChange={(value) => void run("Saving core", async () => {
          await api("/api/settings", { method: "PUT", body: JSON.stringify({ core: value }) })
          await onSaved()
        })}>
          <SelectTrigger><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="azerothcore">AzerothCore</SelectItem>
            <SelectItem value="trinitycore-335">TrinityCore 3.3.5 (export refused)</SelectItem>
          </SelectContent>
        </Select>
      </Label>
      <Label>Anthropic key {secrets.anthropic ? "(stored)" : "(empty)"}
        <Input type="password" onBlur={(event) => {
          if (!event.target.value) return
          void run("Saving key", async () => {
            await api("/api/secrets/anthropic", { method: "PUT", body: JSON.stringify({ value: event.target.value }) })
            event.target.value = ""
            await onSaved()
          })
        }} placeholder="Paste a key, then leave the field" />
      </Label>
      <Label>xAI key {secrets.xai ? "(stored)" : "(empty)"}
        <Input type="password" onBlur={(event) => {
          if (!event.target.value) return
          void run("Saving key", async () => {
            await api("/api/secrets/xai", { method: "PUT", body: JSON.stringify({ value: event.target.value }) })
            event.target.value = ""
            await onSaved()
          })
        }} />
      </Label>
      {usage && <p className="text-sm">Recorded usage: {usage.prompt_tokens} prompt tokens, {usage.completion_tokens} completion tokens, estimated ${usage.cost_usd}. The estimate is $3 / 1M input and $15 / 1M output, not a provider invoice.</p>}
    </div>
  )
}

function LayerToggles({ layers, setLayers }: { layers: typeof DEFAULT_LAYERS; setLayers: (layers: typeof DEFAULT_LAYERS) => void }) {
  return (
    <div className="flex flex-wrap gap-3 text-sm">
      {(Object.keys(layers) as (keyof typeof layers)[]).map((key) => (
        <label key={key} className="flex items-center gap-1">
          <input type="checkbox" checked={layers[key]} onChange={(event) => setLayers({ ...layers, [key]: event.target.checked })} />
          {key}
        </label>
      ))}
    </div>
  )
}
