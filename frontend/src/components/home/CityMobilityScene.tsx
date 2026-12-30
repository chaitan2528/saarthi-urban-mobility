import { Component, useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { useI18n } from '../../i18n'
import { CitySceneFallback } from './CitySceneFallback'
import { createCityTextures } from './scene/cityMaterials'
import { CityArchitecture } from './scene/CityArchitecture'
import { UrbanInfrastructure } from './scene/UrbanInfrastructure'
import { TransitVehicles } from './scene/TransitVehicles'
import { MobilityNetworkOverlay } from './scene/MobilityNetworkOverlay'

interface CityMobilitySceneProps {
  reducedMotion: boolean
  isCompactViewport: boolean
}

interface ErrorBoundaryState {
  hasError: boolean
}

class CanvasErrorBoundary extends Component<
  { fallback: ReactNode; children: ReactNode },
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = { hasError: false }

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true }
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback
    }
    return this.props.children
  }
}

function InteractiveCityGroup({
  reducedMotion,
  isCompactViewport,
  children,
}: {
  reducedMotion: boolean
  isCompactViewport: boolean
  children: ReactNode
}) {
  const groupRef = useRef<THREE.Group>(null)

  useFrame(({ clock, pointer }) => {
    const group = groupRef.current
    if (!group || reducedMotion || isCompactViewport) return

    const t = clock.getElapsedTime()
    const targetRotY = pointer.x * 0.08 + Math.sin(t * 0.22) * 0.02
    const targetRotX = -pointer.y * 0.04

    group.rotation.y = THREE.MathUtils.lerp(group.rotation.y, targetRotY, 0.045)
    group.rotation.x = THREE.MathUtils.lerp(group.rotation.x, targetRotX, 0.045)
  })

  return (
    <group ref={groupRef} position={[0, -0.35, 0]}>
      {children}
    </group>
  )
}

function CitySceneContent({
  reducedMotion,
  isCompactViewport,
}: CityMobilitySceneProps) {
  const textures = useMemo(() => createCityTextures(), [])

  useEffect(() => {
    return () => {
      textures.dispose()
    }
  }, [textures])

  return (
    <>
      <fog attach="fog" args={['#F8FAFC', 12.5, 22]} />

      {/* Balanced architectural lighting: sky/ground fill + soft key sun + cool rim */}
      <hemisphereLight args={['#F8FAFC', '#CBD5E1', 0.72]} />
      <directionalLight
        position={[8, 12, 6]}
        intensity={1.15}
        color="#FFFFFF"
        castShadow={!isCompactViewport}
        shadow-mapSize={[1024, 1024]}
        shadow-camera-near={1}
        shadow-camera-far={28}
        shadow-camera-left={-6}
        shadow-camera-right={6}
        shadow-camera-top={6}
        shadow-camera-bottom={-6}
        shadow-bias={-0.0005}
      />
      <directionalLight
        position={[-7, 5, -5]}
        intensity={0.38}
        color="#BAE6FD"
      />

      <InteractiveCityGroup
        reducedMotion={reducedMotion}
        isCompactViewport={isCompactViewport}
      >
        <UrbanInfrastructure compact={isCompactViewport} />
        <CityArchitecture textures={textures} compact={isCompactViewport} />
        <TransitVehicles
          reducedMotion={reducedMotion}
          compact={isCompactViewport}
        />
        <MobilityNetworkOverlay reducedMotion={reducedMotion} />
      </InteractiveCityGroup>
    </>
  )
}

function supportsWebGL(): boolean {
  if (typeof window === 'undefined') return false
  try {
    const canvas = document.createElement('canvas')
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext('webgl2') || canvas.getContext('webgl')),
    )
  } catch {
    return false
  }
}

export default function CityMobilityScene({
  reducedMotion,
  isCompactViewport,
}: CityMobilitySceneProps) {
  const { t } = useI18n()
  const containerRef = useRef<HTMLDivElement>(null)
  const [webglSupported] = useState(() => supportsWebGL())
  const [isVisible, setIsVisible] = useState(true)

  useEffect(() => {
    const node = containerRef.current
    if (!node || typeof IntersectionObserver === 'undefined') return

    const observer = new IntersectionObserver(
      (entries) => {
        const entry = entries[0]
        if (entry) {
          setIsVisible(entry.isIntersecting)
        }
      },
      { threshold: 0.05 },
    )

    observer.observe(node)
    return () => observer.disconnect()
  }, [])

  if (!webglSupported) {
    return <CitySceneFallback />
  }

  const frameloopMode =
    reducedMotion || !isVisible || isCompactViewport ? 'demand' : 'always'

  return (
    <div className="flex w-full flex-col items-center">
      <div
        ref={containerRef}
        className="relative h-[300px] w-full sm:h-[380px] lg:h-[460px]"
        style={{
          maskImage:
            'radial-gradient(ellipse 86% 84% at 50% 50%, #000 66%, transparent 100%)',
          WebkitMaskImage:
            'radial-gradient(ellipse 86% 84% at 50% 50%, #000 66%, transparent 100%)',
        }}
      >
        <CanvasErrorBoundary fallback={<CitySceneFallback />}>
          <Canvas
            shadows={!isCompactViewport ? 'soft' : false}
            dpr={isCompactViewport ? [1, 1] : [1, 1.5]}
            frameloop={frameloopMode}
            camera={{
              fov: 32,
              near: 0.1,
              far: 60,
              position: isCompactViewport ? [9.2, 7.6, 9.5] : [8.4, 7.0, 8.8],
            }}
            gl={{
              antialias: true,
              alpha: true,
              powerPreference: 'low-power',
              toneMapping: THREE.ACESFilmicToneMapping,
              toneMappingExposure: 1.04,
            }}
            aria-hidden="true"
          >
            <CitySceneContent
              reducedMotion={reducedMotion}
              isCompactViewport={isCompactViewport}
            />
          </Canvas>
        </CanvasErrorBoundary>
      </div>

      {/* Concise Network Legend */}
      <div className="mt-1 flex flex-wrap items-center justify-center gap-x-4 gap-y-1 text-[length:var(--text-xs)] text-[var(--color-text-secondary)]">
        <span className="inline-flex items-center gap-1.5">
          <span
            className="h-0.5 w-3.5 rounded bg-[var(--color-navy)]"
            aria-hidden="true"
          />
          {t('hero.sceneTransit')}
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span
            className="h-0 w-3.5 border-t-2 border-dashed border-[var(--color-cyan)]"
            aria-hidden="true"
          />
          {t('hero.sceneFeeder')}
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span
            className="h-0.5 w-3.5 rounded bg-[var(--color-brand-violet)]"
            aria-hidden="true"
          />
          {t('hero.sceneInclusive')}
        </span>
      </div>
    </div>
  )
}
