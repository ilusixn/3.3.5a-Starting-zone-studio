import { useMemo, useRef, useState, type PointerEvent } from "react"
import type { Project } from "./api"

type Layers = {
  regions: boolean
  roads: boolean
  npcs: boolean
  spawns: boolean
  camps: boolean
  patrols: boolean
  aggro: boolean
  quests: boolean
  props: boolean
}

const COLORS: Record<string, string> = {
  settlement: "#7d9a6a",
  landmark: "#d08a45",
  wildlife: "#3d6e8c",
  territory: "#d08a45",
  danger: "#a33b32",
  transport: "#e6e1d6",
}

export function MapCanvas({
  project,
  layers,
  editable,
  onMoveRegion,
}: {
  project: Project
  layers: Layers
  editable: boolean
  onMoveRegion: (id: string, x: number, y: number) => void
}) {
  const ref = useRef<SVGSVGElement>(null)
  const [drag, setDrag] = useState<{ id: string; x: number; y: number } | null>(null)
  const frame = useMemo(() => frameOf(project), [project])
  const starters = new Set(project.quests.filter((quest) => !quest.deleted).map((quest) => quest.starter_npc))
  const regions = project.layout.regions.filter((row) => !row.deleted)
  const labels = useMemo(() => placeLabels(regions, frame), [regions, frame])

  function toWorld(event: PointerEvent<SVGSVGElement>) {
    const svg = ref.current
    if (!svg) return null
    const box = svg.getBoundingClientRect()
    const px = (event.clientX - box.left) / box.width
    const py = (event.clientY - box.top) / box.height
    return { x: frame.minX + px * frame.span, y: frame.maxY - py * frame.span }
  }

  return (
    <svg
      ref={ref}
      viewBox={`0 0 ${frame.span} ${frame.span}`}
      className="h-[min(70vh,640px)] w-full rounded-lg border border-border bg-[#10130f]"
      onPointerMove={(event) => {
        if (!drag) return
        const world = toWorld(event)
        if (world) setDrag({ ...drag, x: world.x, y: world.y })
      }}
      onPointerUp={() => {
        if (drag) onMoveRegion(drag.id, Math.round(drag.x * 100) / 100, Math.round(drag.y * 100) / 100)
        setDrag(null)
      }}
    >
      <rect width={frame.span} height={frame.span} fill="#10130f" />
      {layers.regions && regions.map((region) => {
        const at = drag?.id === region.id ? drag : region
        return (
          <g key={region.id}>
            <circle
              cx={at.x - frame.minX}
              cy={frame.maxY - at.y}
              r={region.radius}
              fill={COLORS[region.kind] || "#9a9486"}
              fillOpacity={0.18}
              stroke={COLORS[region.kind] || "#9a9486"}
              strokeWidth={2}
              style={{ cursor: editable && !region.locked ? "grab" : "default" }}
              onPointerDown={(event) => {
                if (!editable || region.locked) return
                event.currentTarget.setPointerCapture(event.pointerId)
                setDrag({ id: region.id, x: region.x, y: region.y })
              }}
            />
          </g>
        )
      })}
      {layers.roads && project.layout.roads.filter((road) => !road.deleted).map((road) => (
        <polyline
          key={road.id}
          fill="none"
          stroke="#9a9486"
          strokeWidth={3}
          points={road.points.map((point) => `${point[0] - frame.minX},${frame.maxY - point[1]}`).join(" ")}
        />
      ))}
      {layers.patrols && project.patrols.filter((row) => !row.deleted).map((patrol) => (
        <polyline
          key={patrol.id}
          fill="none"
          stroke="#d08a45"
          strokeDasharray="8 6"
          strokeWidth={2}
          points={patrol.points.map((point) => `${point[0] - frame.minX},${frame.maxY - point[1]}`).join(" ")}
        />
      ))}
      {layers.aggro && project.spawns.filter((row) => !row.deleted && row.reaction === "hostile").map((spawn) => (
        <circle
          key={`aggro-${spawn.id}`}
          cx={spawn.x - frame.minX}
          cy={frame.maxY - spawn.y}
          r={spawn.aggro_range || 20}
          fill="#a33b32"
          fillOpacity={0.08}
          stroke="#a33b32"
          strokeOpacity={0.4}
        />
      ))}
      {layers.spawns && project.spawns.filter((row) => !row.deleted).map((spawn) => (
        <circle key={spawn.id} cx={spawn.x - frame.minX} cy={frame.maxY - spawn.y} r={4} fill={spawn.reaction === "hostile" ? "#a33b32" : "#3d6e8c"} />
      ))}
      {layers.camps && project.camps.filter((row) => !row.deleted).map((camp) => (
        <rect key={camp.id} x={camp.x - frame.minX - 8} y={frame.maxY - camp.y - 8} width={16} height={16} fill="none" stroke="#a33b32" strokeWidth={2} />
      ))}
      {(layers.npcs || layers.quests) && project.npcs.filter((row) => !row.deleted && (layers.npcs || starters.has(row.id))).map((npc) => (
        <circle key={npc.id} cx={npc.x - frame.minX} cy={frame.maxY - npc.y} r={layers.quests && starters.has(npc.id) ? 5 : 3.5} fill={layers.quests && starters.has(npc.id) ? "#e6e1d6" : "#d08a45"} />
      ))}
      {layers.props && project.props.filter((row) => !row.deleted).map((prop) => (
        <circle key={prop.id} cx={prop.x - frame.minX} cy={frame.maxY - prop.y} r={2.5} fill="#7d9a6a" />
      ))}
      {layers.regions && regions.map((region) => {
        const label = labels.get(region.id)
        if (!label) return null
        const caption = `${region.name} ${region.level_min}-${region.level_max}`
        const width = Math.max(label.w, caption.length * label.size * 0.56)
        return (
          <g key={`label-${region.id}`}>
            <rect x={label.x - width / 2} y={label.y - label.size} width={width} height={label.size + 6} rx={4} fill="#10130f" />
            <text x={label.x} y={label.y} textAnchor="middle" fill="#e6e1d6" fontSize={label.size}>{caption}</text>
          </g>
        )
      })}
    </svg>
  )
}

function placeLabels(regions: { id: string; name: string; x: number; y: number; radius: number; level_min: number; level_max: number }[], frame: { minX: number; maxY: number; span: number }) {
  const size = Math.max(frame.span / 42, 18)
  const placed: { x: number; y: number; w: number; h: number }[] = []
  const labels = new Map<string, { x: number; y: number; size: number; w: number }>()
  for (const region of regions) {
    const caption = `${region.name} ${region.level_min}-${region.level_max}`
    const width = Math.max(70, caption.length * size * 0.56)
    const x0 = region.x - frame.minX
    const y0 = frame.maxY - region.y
    let x = region.radius < 45 ? x0 + region.radius + width / 2 + 8 : x0
    let y = region.radius < 45 ? y0 : y0 - region.radius - size
    let guard = 0
    while (placed.some((box) => Math.abs(box.x - x) < (box.w + width) / 2 && Math.abs(box.y - y) < size + 4) && guard < 8) {
      x += width * 0.15
      y -= size + 6
      guard += 1
    }
    placed.push({ x, y, w: width, h: size })
    labels.set(region.id, { x, y, size, w: width })
  }
  return labels
}

function frameOf(project: Project) {
  const points: number[][] = []
  for (const region of project.layout.regions) points.push([region.x, region.y])
  for (const road of project.layout.roads) points.push(...road.points)
  if (points.length === 0) return { minX: 0, maxY: 100, span: 100 }
  const xs = points.map((point) => point[0])
  const ys = points.map((point) => point[1])
  const minX = Math.min(...xs) - 280
  const maxX = Math.max(...xs) + 280
  const minY = Math.min(...ys) - 220
  const maxY = Math.max(...ys) + 220
  const span = Math.max(maxX - minX, maxY - minY, 200)
  return { minX, maxY, span }
}

export const DEFAULT_LAYERS: Layers = {
  regions: true,
  roads: true,
  npcs: true,
  spawns: true,
  camps: true,
  patrols: true,
  aggro: false,
  quests: false,
  props: false,
}
