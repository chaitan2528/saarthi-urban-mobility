import * as THREE from 'three'

export interface CityTextureSet {
  glassFacade: THREE.CanvasTexture
  commercialFacade: THREE.CanvasTexture
  residentialFacade: THREE.CanvasTexture
  dispose: () => void
}

function createFacadeTexture(
  bgColor: string,
  frameColor: string,
  windowColor: string,
  litColor: string,
  cols: number,
  rows: number,
  seedOffset: number,
): THREE.CanvasTexture {
  const canvas = document.createElement('canvas')
  canvas.width = 256
  canvas.height = 512
  const ctx = canvas.getContext('2d')

  if (ctx) {
    ctx.fillStyle = bgColor
    ctx.fillRect(0, 0, canvas.width, canvas.height)

    const padX = 12
    const padY = 14
    const cellW = (canvas.width - padX * 2) / cols
    const cellH = (canvas.height - padY * 2) / rows

    for (let r = 0; r < rows; r++) {
      // Subtle floor spandrel band
      ctx.fillStyle = frameColor
      ctx.fillRect(0, padY + r * cellH, canvas.width, 3)

      for (let c = 0; c < cols; c++) {
        const hash = ((r * 37 + c * 17 + seedOffset) % 11) / 11
        const isLit = hash > 0.72
        ctx.fillStyle = isLit ? litColor : windowColor

        const x = padX + c * cellW + 3
        const y = padY + r * cellH + 5
        const w = Math.max(4, cellW - 6)
        const h = Math.max(6, cellH - 10)
        ctx.fillRect(x, y, w, h)
      }
    }
  }

  const texture = new THREE.CanvasTexture(canvas)
  texture.wrapS = THREE.RepeatWrapping
  texture.wrapT = THREE.RepeatWrapping
  texture.colorSpace = THREE.SRGBColorSpace
  texture.anisotropy = 4
  return texture
}

export function createCityTextures(): CityTextureSet {
  const glassFacade = createFacadeTexture(
    '#1E3A5F',
    '#0F2740',
    '#38BDF8',
    '#E0F2FE',
    6,
    14,
    3,
  )
  const commercialFacade = createFacadeTexture(
    '#E2E8F0',
    '#CBD5E1',
    '#475569',
    '#BAE6FD',
    5,
    10,
    7,
  )
  const residentialFacade = createFacadeTexture(
    '#F8FAFC',
    '#E2E8F0',
    '#64748B',
    '#FEF3C7',
    4,
    12,
    13,
  )

  return {
    glassFacade,
    commercialFacade,
    residentialFacade,
    dispose: () => {
      glassFacade.dispose()
      commercialFacade.dispose()
      residentialFacade.dispose()
    },
  }
}
