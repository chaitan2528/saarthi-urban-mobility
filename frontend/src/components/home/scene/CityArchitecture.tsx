import { useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import type { CityTextureSet } from './cityMaterials'

interface CityArchitectureProps {
  textures: CityTextureSet
  compact: boolean
}

interface GlassTowerSpec {
  x: number
  z: number
  w: number
  d: number
  h: number
  hasSpire?: boolean
}

interface ResidentialSpec {
  x: number
  z: number
  w: number
  d: number
  floors: number
}

interface CommercialSpec {
  x: number
  z: number
  w: number
  d: number
  h: number
}

// Placed strictly in urban quadrants framing the central boulevard so routes stay unobstructed
const GLASS_TOWERS: GlassTowerSpec[] = [
  { x: -2.95, z: -2.75, w: 1.05, d: 1.05, h: 2.95, hasSpire: true },
  { x: 2.9, z: -2.85, w: 1.12, d: 0.98, h: 3.35, hasSpire: true },
  { x: -3.25, z: 2.65, w: 0.96, d: 0.96, h: 2.25 },
]

const RESIDENTIAL_TOWERS: ResidentialSpec[] = [
  { x: -1.45, z: -2.85, w: 0.95, d: 0.85, floors: 6 },
  { x: 3.15, z: 2.65, w: 1.02, d: 0.88, floors: 5 },
  { x: -4.25, z: -1.1, w: 0.88, d: 0.95, floors: 5 },
]

const COMMERCIAL_BUILDINGS: CommercialSpec[] = [
  { x: 1.45, z: -2.75, w: 1.15, d: 0.88, h: 1.35 },
  { x: -2.85, z: 0.1, w: 0.92, d: 1.15, h: 1.25 },
  { x: 4.25, z: -1.15, w: 0.95, d: 1.05, h: 1.55 },
  { x: -1.55, z: 2.8, w: 1.18, d: 0.88, h: 1.18 },
]

function GlassSkyscraper({
  spec,
  texture,
}: {
  spec: GlassTowerSpec
  texture: THREE.CanvasTexture
}) {
  const podiumH = 0.42
  const shaftH = spec.h * 0.72
  const crownH = spec.h - podiumH - shaftH

  return (
    <group position={[spec.x, 0, spec.z]}>
      {/* Architectural stone podium */}
      <mesh position={[0, podiumH / 2, 0]} castShadow receiveShadow>
        <boxGeometry args={[spec.w + 0.16, podiumH, spec.d + 0.16]} />
        <meshStandardMaterial color="#E2E8F0" roughness={0.75} />
      </mesh>

      {/* Main glass curtain-wall shaft */}
      <mesh position={[0, podiumH + shaftH / 2, 0]} castShadow receiveShadow>
        <boxGeometry args={[spec.w, shaftH, spec.d]} />
        <meshPhysicalMaterial
          map={texture}
          roughness={0.22}
          metalness={0.45}
          clearcoat={0.5}
          clearcoatRoughness={0.2}
        />
      </mesh>

      {/* Setback upper crown */}
      <mesh
        position={[0, podiumH + shaftH + crownH / 2, 0]}
        castShadow
        receiveShadow
      >
        <boxGeometry args={[spec.w * 0.76, crownH, spec.d * 0.76]} />
        <meshPhysicalMaterial
          map={texture}
          roughness={0.2}
          metalness={0.5}
          clearcoat={0.6}
        />
      </mesh>

      {/* Rooftop parapet & mechanical penthouse */}
      <mesh position={[0, spec.h + 0.08, 0]} castShadow>
        <boxGeometry args={[spec.w * 0.42, 0.16, spec.d * 0.42]} />
        <meshStandardMaterial color="#102A43" roughness={0.5} metalness={0.2} />
      </mesh>

      {/* Subtle architectural cyan crown trim */}
      <mesh position={[0, spec.h + 0.01, 0]}>
        <boxGeometry args={[spec.w * 0.78, 0.03, spec.d * 0.78]} />
        <meshStandardMaterial
          color="#06B6D4"
          emissive="#06B6D4"
          emissiveIntensity={0.25}
        />
      </mesh>

      {spec.hasSpire && (
        <mesh position={[0, spec.h + 0.36, 0]}>
          <cylinderGeometry args={[0.015, 0.03, 0.44, 8]} />
          <meshStandardMaterial color="#64748B" metalness={0.6} roughness={0.3} />
        </mesh>
      )}
    </group>
  )
}

function ResidentialTower({
  spec,
  texture,
}: {
  spec: ResidentialSpec
  texture: THREE.CanvasTexture
}) {
  const floorH = 0.28
  const totalH = spec.floors * floorH
  const balconyRef = useRef<THREE.InstancedMesh>(null)

  useEffect(() => {
    const mesh = balconyRef.current
    if (!mesh) return
    const dummy = new THREE.Object3D()

    for (let i = 0; i < spec.floors; i++) {
      const y = (i + 1) * floorH - 0.03
      dummy.position.set(0, y, 0)
      dummy.scale.set(spec.w + 0.12, 0.045, spec.d + 0.12)
      dummy.updateMatrix()
      mesh.setMatrixAt(i, dummy.matrix)
    }
    mesh.instanceMatrix.needsUpdate = true
  }, [spec.floors, spec.w, spec.d, floorH])

  return (
    <group position={[spec.x, 0, spec.z]}>
      {/* Warm residential core */}
      <mesh position={[0, totalH / 2, 0]} castShadow receiveShadow>
        <boxGeometry args={[spec.w, totalH, spec.d]} />
        <meshStandardMaterial map={texture} roughness={0.7} />
      </mesh>

      {/* Instanced projecting balcony slabs */}
      <instancedMesh
        ref={balconyRef}
        args={[undefined, undefined, spec.floors]}
        castShadow
      >
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial color="#CBD5E1" roughness={0.8} />
      </instancedMesh>

      {/* Rooftop pergola / utility structure */}
      <mesh position={[0.14, totalH + 0.08, -0.1]} castShadow>
        <boxGeometry args={[spec.w * 0.45, 0.16, spec.d * 0.45]} />
        <meshStandardMaterial color="#475569" roughness={0.7} />
      </mesh>
    </group>
  )
}

function CommercialBuilding({
  spec,
  texture,
}: {
  spec: CommercialSpec
  texture: THREE.CanvasTexture
}) {
  return (
    <group position={[spec.x, 0, spec.z]}>
      {/* Recessed ground-floor retail/colonnade */}
      <mesh position={[0, 0.16, 0]} castShadow receiveShadow>
        <boxGeometry args={[spec.w * 0.92, 0.32, spec.d * 0.92]} />
        <meshStandardMaterial color="#334155" roughness={0.5} />
      </mesh>

      {/* Upper commercial volume */}
      <mesh
        position={[0, 0.32 + (spec.h - 0.32) / 2, 0]}
        castShadow
        receiveShadow
      >
        <boxGeometry args={[spec.w, spec.h - 0.32, spec.d]} />
        <meshStandardMaterial map={texture} roughness={0.62} />
      </mesh>

      {/* Rooftop skylight frame */}
      <mesh position={[0, spec.h + 0.04, 0]} castShadow>
        <boxGeometry args={[spec.w * 0.56, 0.08, spec.d * 0.52]} />
        <meshPhysicalMaterial
          color="#BAE6FD"
          roughness={0.18}
          metalness={0.2}
          clearcoat={0.5}
        />
      </mesh>
    </group>
  )
}

function CentralTransitHub() {
  return (
    <group position={[0.05, 0, -0.1]}>
      {/* Raised civic station platform */}
      <mesh position={[0, 0.05, 0]} receiveShadow castShadow>
        <boxGeometry args={[1.45, 0.1, 1.05]} />
        <meshStandardMaterial color="#F8FAFC" roughness={0.7} />
      </mesh>

      {/* Structural navy columns */}
      {[
        [-0.52, -0.34],
        [0.52, -0.34],
        [-0.52, 0.34],
        [0.52, 0.34],
      ].map(([cx, cz], i) => (
        <mesh key={i} position={[cx, 0.28, cz]} castShadow>
          <cylinderGeometry args={[0.032, 0.038, 0.42, 10]} />
          <meshStandardMaterial color="#102A43" metalness={0.35} roughness={0.4} />
        </mesh>
      ))}

      {/* Sculpted cantilevered transit roof canopy */}
      <mesh position={[0, 0.51, 0]} rotation={[0.04, 0, 0]} castShadow>
        <boxGeometry args={[1.6, 0.05, 1.18]} />
        <meshPhysicalMaterial
          color="#FFFFFF"
          roughness={0.25}
          metalness={0.15}
          clearcoat={0.4}
        />
      </mesh>

      {/* Cyan transit fascia accent */}
      <mesh position={[0, 0.51, 0.6]} rotation={[0.04, 0, 0]}>
        <boxGeometry args={[1.56, 0.045, 0.03]} />
        <meshStandardMaterial
          color="#06B6D4"
          emissive="#06B6D4"
          emissiveIntensity={0.3}
        />
      </mesh>
    </group>
  )
}

export function CityArchitecture({ textures, compact }: CityArchitectureProps) {
  const commercialList = useMemo(
    () => (compact ? COMMERCIAL_BUILDINGS.slice(0, 2) : COMMERCIAL_BUILDINGS),
    [compact],
  )
  const residentialList = useMemo(
    () => (compact ? RESIDENTIAL_TOWERS.slice(0, 2) : RESIDENTIAL_TOWERS),
    [compact],
  )

  return (
    <group>
      <CentralTransitHub />
      {GLASS_TOWERS.map((spec, idx) => (
        <GlassSkyscraper
          key={`glass-${idx}`}
          spec={spec}
          texture={textures.glassFacade}
        />
      ))}
      {residentialList.map((spec, idx) => (
        <ResidentialTower
          key={`res-${idx}`}
          spec={spec}
          texture={textures.residentialFacade}
        />
      ))}
      {commercialList.map((spec, idx) => (
        <CommercialBuilding
          key={`comm-${idx}`}
          spec={spec}
          texture={textures.commercialFacade}
        />
      ))}
    </group>
  )
}
