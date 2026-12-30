import { useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'

interface UrbanInfrastructureProps {
  compact: boolean
}

const TREE_POSITIONS: Array<[number, number, number]> = [
  [1.05, 0, 1.55],
  [1.75, 0, 1.55],
  [1.05, 0, 2.35],
  [1.85, 0, 2.2],
  [-0.85, 0, -1.65],
  [-1.95, 0, -1.65],
  [2.15, 0, -1.65],
  [-2.2, 0, 1.6],
  [3.45, 0, -1.55],
  [-3.55, 0, -1.55],
]

const STREETLIGHT_POSITIONS: Array<[number, number, number, number]> = [
  [-2.2, 0, -0.58, 0],
  [-0.95, 0, -0.58, 0],
  [1.1, 0, -0.58, 0],
  [2.55, 0, -0.58, 0],
  [-2.2, 0, 0.58, Math.PI],
  [1.1, 0, 0.58, Math.PI],
  [2.55, 0, 0.58, Math.PI],
]

function InstancedTrees({ compact }: { compact: boolean }) {
  const trunkRef = useRef<THREE.InstancedMesh>(null)
  const canopyRef = useRef<THREE.InstancedMesh>(null)

  const positions = useMemo(
    () => (compact ? TREE_POSITIONS.slice(0, 5) : TREE_POSITIONS),
    [compact],
  )

  useEffect(() => {
    const trunks = trunkRef.current
    const canopies = canopyRef.current
    if (!trunks || !canopies) return

    const dummy = new THREE.Object3D()
    positions.forEach(([x, y, z], i) => {
      const scale = 0.88 + (i % 3) * 0.12
      dummy.position.set(x, y + 0.14 * scale, z)
      dummy.scale.set(scale, scale, scale)
      dummy.updateMatrix()
      trunks.setMatrixAt(i, dummy.matrix)

      dummy.position.set(x, y + 0.38 * scale, z)
      dummy.scale.set(scale, scale * 1.15, scale)
      dummy.updateMatrix()
      canopies.setMatrixAt(i, dummy.matrix)
    })
    trunks.instanceMatrix.needsUpdate = true
    canopies.instanceMatrix.needsUpdate = true
  }, [positions])

  return (
    <group>
      <instancedMesh ref={trunkRef} args={[undefined, undefined, positions.length]}>
        <cylinderGeometry args={[0.028, 0.04, 0.28, 7]} />
        <meshStandardMaterial color="#64748B" roughness={0.9} />
      </instancedMesh>
      <instancedMesh
        ref={canopyRef}
        args={[undefined, undefined, positions.length]}
        castShadow
      >
        <dodecahedronGeometry args={[0.19, 1]} />
        <meshStandardMaterial color="#22C55E" roughness={0.85} />
      </instancedMesh>
    </group>
  )
}

function InstancedStreetlights({ compact }: { compact: boolean }) {
  const poleRef = useRef<THREE.InstancedMesh>(null)
  const lampRef = useRef<THREE.InstancedMesh>(null)

  const lights = useMemo(
    () => (compact ? STREETLIGHT_POSITIONS.slice(0, 4) : STREETLIGHT_POSITIONS),
    [compact],
  )

  useEffect(() => {
    const poles = poleRef.current
    const lamps = lampRef.current
    if (!poles || !lamps) return

    const dummy = new THREE.Object3D()
    lights.forEach(([x, y, z, rot], i) => {
      dummy.position.set(x, y + 0.28, z)
      dummy.rotation.set(0, rot, 0)
      dummy.scale.set(1, 1, 1)
      dummy.updateMatrix()
      poles.setMatrixAt(i, dummy.matrix)

      const offsetZ = rot === 0 ? 0.07 : -0.07
      dummy.position.set(x, y + 0.56, z + offsetZ)
      dummy.rotation.set(0, rot, 0)
      dummy.updateMatrix()
      lamps.setMatrixAt(i, dummy.matrix)
    })

    poles.instanceMatrix.needsUpdate = true
    lamps.instanceMatrix.needsUpdate = true
  }, [lights])

  return (
    <group>
      <instancedMesh ref={poleRef} args={[undefined, undefined, lights.length]}>
        <cylinderGeometry args={[0.015, 0.02, 0.56, 6]} />
        <meshStandardMaterial color="#334155" metalness={0.5} roughness={0.4} />
      </instancedMesh>
      <instancedMesh ref={lampRef} args={[undefined, undefined, lights.length]}>
        <boxGeometry args={[0.04, 0.02, 0.14]} />
        <meshStandardMaterial
          color="#E0F2FE"
          emissive="#E0F2FE"
          emissiveIntensity={0.45}
        />
      </instancedMesh>
    </group>
  )
}

function BusShelter({ position, rotationY = 0 }: { position: [number, number, number]; rotationY?: number }) {
  return (
    <group position={position} rotation={[0, rotationY, 0]}>
      {/* Shelter pad */}
      <mesh position={[0, 0.02, 0]} receiveShadow>
        <boxGeometry args={[0.64, 0.04, 0.28]} />
        <meshStandardMaterial color="#CBD5E1" roughness={0.85} />
      </mesh>
      {/* Rear glass panel */}
      <mesh position={[0, 0.16, -0.1]}>
        <boxGeometry args={[0.56, 0.24, 0.02]} />
        <meshPhysicalMaterial color="#BAE6FD" roughness={0.15} transparent opacity={0.75} />
      </mesh>
      {/* Bench */}
      <mesh position={[0, 0.08, -0.02]}>
        <boxGeometry args={[0.42, 0.03, 0.09]} />
        <meshStandardMaterial color="#102A43" roughness={0.6} />
      </mesh>
      {/* Shelter canopy */}
      <mesh position={[0, 0.3, 0]} castShadow>
        <boxGeometry args={[0.64, 0.03, 0.3]} />
        <meshStandardMaterial color="#06B6D4" roughness={0.4} />
      </mesh>
    </group>
  )
}

function TrafficSignal({ position }: { position: [number, number, number] }) {
  return (
    <group position={position}>
      <mesh position={[0, 0.22, 0]}>
        <cylinderGeometry args={[0.016, 0.02, 0.44, 6]} />
        <meshStandardMaterial color="#1E293B" metalness={0.5} />
      </mesh>
      <mesh position={[0, 0.42, 0]}>
        <boxGeometry args={[0.055, 0.13, 0.055]} />
        <meshStandardMaterial color="#0F172A" />
      </mesh>
      <mesh position={[0, 0.45, 0.03]}>
        <sphereGeometry args={[0.014, 8, 8]} />
        <meshBasicMaterial color="#16A34A" />
      </mesh>
    </group>
  )
}

function ElevatedOverpass() {
  return (
    <group>
      {/* Elevated deck spanning rear corridor */}
      <mesh position={[0, 0.92, -1.72]} castShadow receiveShadow>
        <boxGeometry args={[9.2, 0.1, 0.56]} />
        <meshStandardMaterial color="#E2E8F0" roughness={0.75} />
      </mesh>
      {/* Dedicated transit lane strip */}
      <mesh position={[0, 0.975, -1.72]}>
        <boxGeometry args={[9.2, 0.01, 0.28]} />
        <meshStandardMaterial color="#334155" roughness={0.9} />
      </mesh>
      {/* Side parapets */}
      <mesh position={[0, 1.0, -1.46]}>
        <boxGeometry args={[9.2, 0.06, 0.04]} />
        <meshStandardMaterial color="#CBD5E1" />
      </mesh>
      <mesh position={[0, 1.0, -1.98]}>
        <boxGeometry args={[9.2, 0.06, 0.04]} />
        <meshStandardMaterial color="#CBD5E1" />
      </mesh>
      {/* Support piers */}
      {[-3.4, -1.2, 1.2, 3.4].map((px, idx) => (
        <mesh key={idx} position={[px, 0.46, -1.72]} castShadow>
          <cylinderGeometry args={[0.08, 0.11, 0.92, 10]} />
          <meshStandardMaterial color="#94A3B8" roughness={0.8} />
        </mesh>
      ))}
    </group>
  )
}

export function UrbanInfrastructure({ compact }: UrbanInfrastructureProps) {
  const dashMarksX = [-3.6, -2.8, -2.0, -1.2, 1.2, 2.0, 2.8, 3.6]
  const dashMarksZ = [-3.2, -2.4, -1.6, 1.4, 2.2, 3.0]
  const crosswalkStripes = [-0.34, -0.2, -0.06, 0.08, 0.22, 0.36]

  return (
    <group>
      {/* Urban datum & subtle ground grid */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.005, 0]} receiveShadow>
        <planeGeometry args={[24, 24]} />
        <meshStandardMaterial color="#F1F5F9" roughness={1} />
      </mesh>

      {/* Raised sidewalk quadrants */}
      {[
        [-2.75, -2.35, 3.9, 3.4],
        [2.75, -2.35, 3.9, 3.4],
        [-2.75, 2.35, 3.9, 3.4],
        [2.75, 2.35, 3.9, 3.4],
      ].map(([x, z, w, d], i) => (
        <mesh key={i} position={[x, 0.015, z]} receiveShadow>
          <boxGeometry args={[w, 0.03, d]} />
          <meshStandardMaterial color="#E2E8F0" roughness={0.9} />
        </mesh>
      ))}

      {/* Pocket Urban Park + Benches */}
      <group position={[1.45, 0.032, 1.95]}>
        <mesh receiveShadow>
          <boxGeometry args={[1.55, 0.02, 1.35]} />
          <meshStandardMaterial color="#DCFCE7" roughness={0.95} />
        </mesh>
        <mesh position={[0, 0.015, 0]}>
          <boxGeometry args={[0.35, 0.012, 1.35]} />
          <meshStandardMaterial color="#F8FAFC" roughness={0.85} />
        </mesh>
        {/* Park benches */}
        <mesh position={[-0.36, 0.05, 0.2]}>
          <boxGeometry args={[0.26, 0.04, 0.09]} />
          <meshStandardMaterial color="#102A43" />
        </mesh>
        <mesh position={[0.36, 0.05, -0.25]}>
          <boxGeometry args={[0.26, 0.04, 0.09]} />
          <meshStandardMaterial color="#102A43" />
        </mesh>
      </group>

      {/* Multi-lane East-West Boulevard */}
      <mesh position={[0, 0.008, 0]} receiveShadow>
        <boxGeometry args={[10.5, 0.016, 1.05]} />
        <meshStandardMaterial color="#334155" roughness={0.9} />
      </mesh>
      {/* Dedicated Cyan Transit Priority Strip */}
      <mesh position={[0, 0.017, 0.36]}>
        <boxGeometry args={[10.5, 0.004, 0.18]} />
        <meshStandardMaterial color="#0E7490" roughness={0.8} />
      </mesh>

      {/* Multi-lane North-South Avenue */}
      <mesh position={[0, 0.008, 0]} receiveShadow>
        <boxGeometry args={[1.05, 0.016, 9.6]} />
        <meshStandardMaterial color="#334155" roughness={0.9} />
      </mesh>

      {/* Dashed Lane Markings */}
      {dashMarksX.map((x) => (
        <mesh key={`dx-${x}`} position={[x, 0.018, 0]}>
          <boxGeometry args={[0.38, 0.004, 0.035]} />
          <meshBasicMaterial color="#F8FAFC" />
        </mesh>
      ))}
      {dashMarksZ.map((z) => (
        <mesh key={`dz-${z}`} position={[0, 0.018, z]}>
          <boxGeometry args={[0.035, 0.004, 0.38]} />
          <meshBasicMaterial color="#F8FAFC" />
        </mesh>
      ))}

      {/* Zebra Pedestrian Crossings around Central Intersection */}
      {crosswalkStripes.map((offset) => (
        <group key={`cw-${offset}`}>
          <mesh position={[-0.72, 0.018, offset]}>
            <boxGeometry args={[0.24, 0.004, 0.07]} />
            <meshBasicMaterial color="#FFFFFF" />
          </mesh>
          <mesh position={[0.72, 0.018, offset]}>
            <boxGeometry args={[0.24, 0.004, 0.07]} />
            <meshBasicMaterial color="#FFFFFF" />
          </mesh>
          <mesh position={[offset, 0.018, -0.72]}>
            <boxGeometry args={[0.07, 0.004, 0.24]} />
            <meshBasicMaterial color="#FFFFFF" />
          </mesh>
          <mesh position={[offset, 0.018, 0.72]}>
            <boxGeometry args={[0.07, 0.004, 0.24]} />
            <meshBasicMaterial color="#FFFFFF" />
          </mesh>
        </group>
      ))}

      {/* Bus Stops */}
      <BusShelter position={[-2.15, 0.03, 0.68]} rotationY={Math.PI} />
      <BusShelter position={[2.25, 0.03, -0.68]} rotationY={0} />

      {/* Traffic Signals */}
      <TrafficSignal position={[-0.64, 0.03, -0.64]} />
      <TrafficSignal position={[0.64, 0.03, 0.64]} />

      {/* Elevated Overpass */}
      <ElevatedOverpass />

      {/* Instanced Trees & Streetlights */}
      <InstancedTrees compact={compact} />
      <InstancedStreetlights compact={compact} />
    </group>
  )
}
