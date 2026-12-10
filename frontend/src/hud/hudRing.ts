/**
 * An animated holographic HUD ring drawn with Three.js.
 *
 * Layers, outside in: corner brackets, a rotating tick dial, a segmented band that fills
 * to `value`, an amber sweep arc, dashed and dotted inner rings, optional thin arcs for
 * secondary values (one per disk, for example) and a scanner wedge. Everything uses
 * additive blending so overlapping layers glow; the canvas adds a CSS drop shadow.
 */
import {
  AdditiveBlending,
  BufferGeometry,
  CircleGeometry,
  Color,
  type ColorRepresentation,
  DoubleSide,
  Group,
  Line,
  LineBasicMaterial,
  LineSegments,
  type Material,
  Mesh,
  MeshBasicMaterial,
  type Object3D,
  PerspectiveCamera,
  RingGeometry,
  Scene,
  Vector3,
  WebGLRenderer,
} from 'three'

export interface HudOptions {
  /** 0-100, or null when there is no reading (the band then idles). */
  value: number | null
  /** Main colour, e.g. '#38bdf8'. */
  color?: string
  /** Second colour for the sweep arc and markers. */
  accent?: string
  /** Extra values (0-100) drawn as thin inner arcs, each in its own colour. */
  secondary?: { value: number; color: string }[]
  /** Rotation speed multiplier; 0 freezes the dial. */
  spin?: number
  /** Tilt the ring back a little so it reads as 3D. */
  tilt?: boolean
}

const SEGMENTS = 56
/** Frame cap: the HUD moves slowly, so 30 fps looks the same and costs about half. */
const FRAME_MS = 1000 / 30
const TAU = Math.PI * 2
const START = Math.PI / 2 // the band fills clockwise from 12 o'clock

function material(color: ColorRepresentation, opacity: number) {
  return new MeshBasicMaterial({
    color,
    transparent: true,
    opacity,
    side: DoubleSide,
    blending: AdditiveBlending,
    depthWrite: false,
  })
}

function lineMaterial(color: ColorRepresentation, opacity: number) {
  return new LineBasicMaterial({
    color,
    transparent: true,
    opacity,
    blending: AdditiveBlending,
    depthWrite: false,
  })
}

function arc(inner: number, outer: number, start: number, length: number, mat: Material) {
  const steps = Math.max(2, Math.ceil((length / TAU) * 96))
  return new Mesh(new RingGeometry(inner, outer, steps, 1, start, length), mat)
}

function circle(radius: number, mat: LineBasicMaterial) {
  const points = Array.from({ length: 129 }, (_, i) => {
    const a = (i / 128) * TAU
    return new Vector3(Math.cos(a) * radius, Math.sin(a) * radius, 0)
  })
  return new Line(new BufferGeometry().setFromPoints(points), mat)
}

function ticks(count: number, inner: number, outer: number, longEvery: number, mat: LineBasicMaterial) {
  const points: Vector3[] = []
  for (let i = 0; i < count; i++) {
    const a = (i / count) * TAU
    const r0 = i % longEvery === 0 ? inner - (outer - inner) : inner
    points.push(
      new Vector3(Math.cos(a) * r0, Math.sin(a) * r0, 0),
      new Vector3(Math.cos(a) * outer, Math.sin(a) * outer, 0),
    )
  }
  return new LineSegments(new BufferGeometry().setFromPoints(points), mat)
}

function reducedMotion() {
  return typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
}

export class HudRing {
  private readonly renderer: WebGLRenderer
  private readonly scene = new Scene()
  private readonly camera = new PerspectiveCamera(32, 1, 0.1, 20)
  private readonly root = new Group()
  private readonly spinners: { obj: Object3D; speed: number }[] = []
  private readonly band: Mesh<RingGeometry, MeshBasicMaterial>[] = []
  private readonly marker: Mesh
  private secondaryGroup = new Group()
  private readonly materials: Material[] = []
  private readonly colorables: { mat: MeshBasicMaterial | LineBasicMaterial; role: 'main' | 'accent' }[] = []
  private shown = 0 // animated fill, 0-1
  private target = 0
  private idle: boolean
  private frame = 0
  private started = performance.now()
  private readonly still = reducedMotion()
  private paused = false
  private lastFrame = 0
  /** Seconds of rotation so far, so that changing speed does not make the dial jump. */
  private turned = 0
  private lastDrawn = performance.now()
  private readonly bandColor = new Color()
  private opts: Required<Omit<HudOptions, 'value' | 'secondary'>>

  constructor(canvas: HTMLCanvasElement, options: HudOptions) {
    // Throws when WebGL is unavailable; the component catches it and shows a flat fallback.
    this.renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true })
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5))
    this.opts = { color: '#38bdf8', accent: '#fbbf24', spin: 1, tilt: true, ...strip(options) }
    this.idle = options.value === null
    this.target = clamp(options.value)
    this.bandColor.set(this.opts.color)
    this.camera.position.set(0, 0, 4.6)
    this.scene.add(this.root)
    this.build()
    this.marker = arc(0.69, 0.87, 0, 0.012, this.track(material('#ffffff', 0.9)))
    this.root.add(this.marker)
    this.setSecondary(options.secondary ?? [])
    this.loop = this.loop.bind(this)
    this.frame = requestAnimationFrame(this.loop)
  }

  private track<M extends Material>(mat: M, role?: 'main' | 'accent'): M {
    this.materials.push(mat)
    if (role && (mat instanceof MeshBasicMaterial || mat instanceof LineBasicMaterial)) {
      this.colorables.push({ mat, role })
    }
    return mat
  }

  private spin(obj: Object3D, speed: number) {
    this.spinners.push({ obj, speed })
    this.root.add(obj)
  }

  private build() {
    const { color } = this.opts
    // Outer frame and four bracket arcs.
    this.root.add(circle(1.02, this.track(lineMaterial(color, 0.35), 'main')))
    const brackets = new Group()
    for (let q = 0; q < 4; q++) {
      brackets.add(arc(1.07, 1.1, q * (TAU / 4) + 0.25, TAU / 4 - 0.5, this.track(material(color, 0.55), 'main')))
    }
    this.spin(brackets, 0.05)
    // Tick dial.
    this.spin(ticks(144, 0.93, 0.98, 6, this.track(lineMaterial(color, 0.75), 'main')), -0.08)
    // Segmented band: dim track plus the lit segments.
    const gap = 0.018
    const size = TAU / SEGMENTS
    for (let i = 0; i < SEGMENTS; i++) {
      const start = START - (i + 1) * size + gap / 2
      const seg = arc(0.7, 0.86, start, size - gap, this.track(material(color, 0.12)))
      this.band.push(seg as Mesh<RingGeometry, MeshBasicMaterial>)
      this.root.add(seg)
    }
    // Amber sweep arc with an end cap, rotating against the dial.
    const sweep = new Group()
    // Decorative, so it uses the main colour: amber is kept for data.
    sweep.add(arc(0.64, 0.665, 0, 1.1, this.track(material(color, 0.4), 'main')))
    sweep.add(arc(0.6, 0.665, 1.1, 0.05, this.track(material(color, 0.6), 'main')))
    this.spin(sweep, 0.35)
    // Dashed and dotted inner rings.
    const dashes = new Group()
    for (let i = 0; i < 24; i++) {
      dashes.add(arc(0.55, 0.57, (i / 24) * TAU, TAU / 48, this.track(material(color, 0.5), 'main')))
    }
    this.spin(dashes, -0.2)
    this.spin(ticks(72, 0.5, 0.52, 9, this.track(lineMaterial(color, 0.45), 'main')), 0.12)
    this.root.add(circle(0.47, this.track(lineMaterial(color, 0.3), 'main')))
    // Scanner wedge.
    const scan = arc(0.48, 0.92, 0, 0.5, this.track(material(color, 0.06), 'main'))
    this.spin(scan, 0.9)
    // Core glow disc.
    this.root.add(new Mesh(new CircleGeometry(0.46, 64), this.track(material('#0b2a4a', 0.35))))
  }

  setValue(value: number | null) {
    this.idle = value === null
    this.target = clamp(value)
    if (this.still) this.render(performance.now())
  }

  setSpin(spin: number) {
    this.opts.spin = spin
  }

  setColors(color?: string, accent?: string) {
    if (color) {
      this.opts.color = color
      this.bandColor.set(color)
    }
    if (accent) this.opts.accent = accent
    for (const { mat, role } of this.colorables) mat.color.set(role === 'main' ? this.opts.color : this.opts.accent)
    if (this.still) this.render(performance.now())
  }

  setSecondary(values: { value: number; color: string }[]) {
    this.root.remove(this.secondaryGroup)
    this.secondaryGroup.traverse((o) => {
      if (o instanceof Mesh) {
        o.geometry.dispose()
        ;(o.material as Material).dispose()
      }
    })
    this.secondaryGroup = new Group()
    // Up to three thin arcs between the dashed ring and the sweep, clear of the centre text.
    values.slice(0, 3).forEach(({ value, color }, i) => {
      const r = 0.625 - i * 0.02
      const v = clamp(value)
      if (v > 0) this.secondaryGroup.add(arc(r - 0.01, r, START - v * TAU, v * TAU, material(color, 0.85)))
      this.secondaryGroup.add(arc(r - 0.01, r, 0, TAU, material(this.opts.color, 0.08)))
    })
    this.root.add(this.secondaryGroup)
  }

  resize(width: number, height: number) {
    if (!width || !height) return
    this.renderer.setSize(width, height, false)
    this.camera.aspect = width / height
    // Keep the whole ring in view whatever the aspect ratio.
    this.camera.position.z = width < height ? 4.6 / this.camera.aspect : 4.6
    this.camera.updateProjectionMatrix()
    if (this.still) this.render(performance.now())
  }

  /** Stop drawing while hidden or covered; resume where it left off. */
  setPaused(paused: boolean) {
    if (paused === this.paused) return
    this.paused = paused
    cancelAnimationFrame(this.frame)
    if (!paused && !this.still) this.frame = requestAnimationFrame(this.loop)
  }

  private loop(now: number) {
    if (this.paused) return
    if (now - this.lastFrame >= FRAME_MS - 1) {
      this.lastFrame = now
      this.render(now)
    }
    if (!this.still) this.frame = requestAnimationFrame(this.loop)
  }

  private render(now: number) {
    const t = (now - this.started) / 1000
    const motion = this.still ? 0 : this.opts.spin
    this.turned += Math.min(0.1, Math.max(0, now - this.lastDrawn) / 1000) * motion
    this.lastDrawn = now
    for (const { obj, speed } of this.spinners) obj.rotation.z = this.turned * speed
    if (this.opts.tilt && !this.still) {
      this.root.rotation.x = -0.32 + Math.sin(t * 0.4) * 0.05
      this.root.rotation.y = Math.sin(t * 0.3) * 0.08
    } else {
      this.root.rotation.x = this.opts.tilt ? -0.3 : 0
    }
    // With no reading the band stays empty (a faint shimmer shows it is alive);
    // otherwise it eases to the value.
    const goal = this.idle ? 0 : this.target
    this.shown = this.still ? goal : this.shown + (goal - this.shown) * 0.12
    const lit = this.shown * SEGMENTS
    const shimmer = this.idle ? 0.04 + 0.03 * Math.sin(t * 1.5) * motion : 0
    this.band.forEach((seg, i) => {
      const on = Math.min(1, Math.max(0, lit - i))
      seg.material.color.copy(this.bandColor)
      seg.material.opacity = 0.08 + shimmer + on * 0.85
    })
    const angle = START - this.shown * TAU
    this.marker.rotation.z = angle
    this.marker.visible = !this.idle
    this.renderer.render(this.scene, this.camera)
  }

  dispose() {
    cancelAnimationFrame(this.frame)
    this.scene.traverse((o) => {
      if (o instanceof Mesh || o instanceof Line) o.geometry.dispose()
    })
    for (const m of this.materials) m.dispose()
    this.renderer.dispose()
  }
}

function clamp(value: number | null | undefined) {
  if (value === null || value === undefined || Number.isNaN(value)) return 0
  return Math.min(100, Math.max(0, value)) / 100
}

function strip(o: HudOptions) {
  const out: Partial<HudOptions> = {}
  if (o.color) out.color = o.color
  if (o.accent) out.accent = o.accent
  if (o.spin !== undefined) out.spin = o.spin
  if (o.tilt !== undefined) out.tilt = o.tilt
  return out as Partial<Required<Omit<HudOptions, 'value' | 'secondary'>>>
}
