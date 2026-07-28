import { useEffect, useRef } from 'react'

export function HelixBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    let animationId: number
    let time = 0

    const resize = () => {
      canvas.width = window.innerWidth
      canvas.height = window.innerHeight
    }
    resize()
    window.addEventListener('resize', resize)

    const particles: Array<{
      x: number; y: number; z: number
      baseX: number; baseY: number
      color: string; size: number
      strand: number; index: number
    }> = []

    const STRANDS = 2
    const PARTICLES_PER_STRAND = 40
    const SPACING = 25

    for (let strand = 0; strand < STRANDS; strand++) {
      for (let i = 0; i < PARTICLES_PER_STRAND; i++) {
        particles.push({
          x: 0, y: 0, z: 0,
          baseX: canvas.width / 2,
          baseY: 100 + i * SPACING,
          color: strand === 0 ? '#06b6d4' : '#8b5cf6',
          size: 3 + Math.random() * 2,
          strand,
          index: i
        })
      }
    }

    const draw = () => {
      const isDark = document.documentElement.classList.contains('dark')
      ctx.fillStyle = isDark ? 'rgba(10, 15, 30, 0.08)' : 'rgba(248, 250, 252, 0.12)'
      ctx.fillRect(0, 0, canvas.width, canvas.height)

      time += 0.015

      particles.forEach((p) => {
        const phase = p.strand === 0 ? 0 : Math.PI
        const angle = time + p.index * 0.3 + phase

        const radius = 120
        p.x = p.baseX + Math.cos(angle) * radius
        p.z = Math.sin(angle) * radius
        p.y = p.baseY + Math.sin(time * 0.5 + p.index * 0.1) * 10

        const scale = (p.z + radius) / (radius * 2)
        const alpha = 0.3 + scale * 0.7

        ctx.beginPath()
        ctx.arc(p.x, p.y, p.size * (0.5 + scale), 0, Math.PI * 2)
        ctx.fillStyle = p.color + Math.floor(alpha * 255).toString(16).padStart(2, '0')
        ctx.fill()

        const gradient = ctx.createRadialGradient(p.x, p.y, 0, p.x, p.y, p.size * 4)
        gradient.addColorStop(0, p.color + '20')
        gradient.addColorStop(1, 'transparent')
        ctx.fillStyle = gradient
        ctx.fillRect(p.x - p.size * 4, p.y - p.size * 4, p.size * 8, p.size * 8)
      })

      for (let i = 0; i < PARTICLES_PER_STRAND; i++) {
        const p1 = particles[i]
        const p2 = particles[i + PARTICLES_PER_STRAND]

        if (p1 && p2) {
          ctx.beginPath()
          ctx.moveTo(p1.x, p1.y)
          ctx.lineTo(p2.x, p2.y)
          ctx.strokeStyle = `rgba(100, 116, 139, ${0.1 + Math.sin(time + i * 0.2) * 0.05})`
          ctx.lineWidth = 1
          ctx.stroke()
        }
      }

      animationId = requestAnimationFrame(draw)
    }

    draw()

    return () => {
      cancelAnimationFrame(animationId)
      window.removeEventListener('resize', resize)
    }
  }, [])

  return (
    <canvas
      ref={canvasRef}
      className="fixed inset-0 pointer-events-none"
      style={{ zIndex: 0 }}
    />
  )
}
