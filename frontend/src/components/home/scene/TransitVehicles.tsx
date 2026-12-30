import { useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'

interface TransitVehiclesProps {
  reducedMotion: boolean
  compact: boolean
}

function CityBus({
  startPos,
  rotationY = 0,
  axis,
  range,
  speed,
  offset,
  reducedMotion,
}: {
  startPos: [number, number, number]
  rotationY?: number
  axis: 'x' | 'z'
  range: [number, number]
  speed: number
  offset: number
  reducedMotion: boolean
}) {
  const ref = useRef<THREE.Group>(null)

  useFrame(({ clock }) => {
    const g = ref.current
    if (!g || reducedMotion) return
    const span = range[1] - range[0]
    const raw = (clock.getElapsedTime() * speed + offset) % 1
    const val = range[0] + raw * span
    g.position[axis] = val
  })

  return (
    <group ref={ref} position={startPos} rotation={[0, rotationY, 0]}>
      {/* Lower navy skirt */}
      <mesh position={[0, 0.07, 0]} castShadow>
        <boxGeometry args={[0.56, 0.07, 0.21]} />
        <meshStandardMaterial color="#102A43" roughness={0.45} />
      </mesh>
      {/* Upper white cabin */}
      <mesh position={[0, 0.145, 0]} castShadow>
        <boxGeometry args={[0.55, 0.09, 0.2]} />
        <meshStandardMaterial color="#FFFFFF" roughness={0.3} />
      </mesh>
      {/* Cyan transit stripe */}
      <mesh position={[0, 0.105, 0]}>
        <boxGeometry args={[0.565, 0.02, 0.214]} />
        <meshStandardMaterial color="#06B6D4" />
      </mesh>
      {/* Side & front windows */}
      <mesh position={[0.02, 0.15, 0]}>
        <boxGeometry args={[0.5, 0.055, 0.206]} />
        <meshPhysicalMaterial color="#1E293B" roughness={0.15} metalness={0.3} />
      </mesh>
      <mesh position={[0.278, 0.145, 0]}>
        <boxGeometry args={[0.015, 0.065, 0.17]} />
        <meshPhysicalMaterial color="#0F172A" roughness={0.1} metalness={0.4} />
      </mesh>
      {/* Rooftop AC pod */}
      <mesh position={[-0.04, 0.2, 0]}>
        <boxGeometry args={[0.22, 0.025, 0.12]} />
        <meshStandardMaterial color="#CBD5E1" />
      </mesh>
      {/* 4 Wheels */}
      {[
        [-0.17, 0.032, 0.1],
        [-0.17, 0.032, -0.1],
        [0.17, 0.032, 0.1],
        [0.17, 0.032, -0.1],
      ].map(([wx, wy, wz], idx) => (
        <mesh key={idx} position={[wx, wy, wz]} rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[0.032, 0.032, 0.024, 10]} />
          <meshStandardMaterial color="#0F172A" roughness={0.85} />
        </mesh>
      ))}
    </group>
  )
}

function Car({
  startPos,
  rotationY = 0,
  color,
  axis,
  range,
  speed,
  offset,
  reducedMotion,
}: {
  startPos: [number, number, number]
  rotationY?: number
  color: string
  axis: 'x' | 'z'
  range: [number, number]
  speed: number
  offset: number
  reducedMotion: boolean
}) {
  const ref = useRef<THREE.Group>(null)

  useFrame(({ clock }) => {
    const g = ref.current
    if (!g || reducedMotion) return
    const span = range[1] - range[0]
    const raw = (clock.getElapsedTime() * speed + offset) % 1
    g.position[axis] = range[0] + raw * span
  })

  return (
    <group ref={ref} position={startPos} rotation={[0, rotationY, 0]}>
      {/* Lower body */}
      <mesh position={[0, 0.048, 0]} castShadow>
        <boxGeometry args={[0.27, 0.052, 0.13]} />
        <meshPhysicalMaterial color={color} roughness={0.35} metalness={0.2} />
      </mesh>
      {/* Cabin */}
      <mesh position={[-0.015, 0.09, 0]} castShadow>
        <boxGeometry args={[0.15, 0.044, 0.11]} />
        <meshPhysicalMaterial color={color} roughness={0.35} metalness={0.2} />
      </mesh>
      {/* Windows */}
      <mesh position={[-0.015, 0.09, 0]}>
        <boxGeometry args={[0.154, 0.032, 0.114]} />
        <meshPhysicalMaterial color="#1E293B" roughness={0.1} metalness={0.3} />
      </mesh>
      {/* 4 Wheels */}
      {[
        [-0.08, 0.022, 0.064],
        [-0.08, 0.022, -0.064],
        [0.08, 0.022, 0.064],
        [0.08, 0.022, -0.064],
      ].map(([wx, wy, wz], idx) => (
        <mesh key={idx} position={[wx, wy, wz]} rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[0.022, 0.022, 0.018, 8]} />
          <meshStandardMaterial color="#0F172A" />
        </mesh>
      ))}
    </group>
  )
}

function TwoWheeler({
  startPos,
  rotationY = 0,
  axis,
  range,
  speed,
  offset,
  reducedMotion,
}: {
  startPos: [number, number, number]
  rotationY?: number
  axis: 'x' | 'z'
  range: [number, number]
  speed: number
  offset: number
  reducedMotion: boolean
}) {
  const ref = useRef<THREE.Group>(null)

  useFrame(({ clock }) => {
    const g = ref.current
    if (!g || reducedMotion) return
    const span = range[1] - range[0]
    const raw = (clock.getElapsedTime() * speed + offset) % 1
    g.position[axis] = range[0] + raw * span
  })

  return (
    <group ref={ref} position={startPos} rotation={[0, rotationY, 0]}>
      {/* Scooter body & seat */}
      <mesh position={[0, 0.048, 0]} castShadow>
        <boxGeometry args={[0.14, 0.036, 0.048]} />
        <meshStandardMaterial color="#0E7490" roughness={0.4} />
      </mesh>
      {/* Front shield / handlebar stem */}
      <mesh position={[0.055, 0.075, 0]} rotation={[0, 0, -0.2]}>
        <boxGeometry args={[0.03, 0.065, 0.042]} />
        <meshStandardMaterial color="#FFFFFF" roughness={0.4} />
      </mesh>
      <mesh position={[0.05, 0.105, 0]}>
        <boxGeometry args={[0.016, 0.014, 0.078]} />
        <meshStandardMaterial color="#1E293B" />
      </mesh>
      {/* 2 Wheels */}
      <mesh position={[-0.048, 0.02, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.02, 0.02, 0.016, 8]} />
        <meshStandardMaterial color="#0F172A" />
      </mesh>
      <mesh position={[0.052, 0.02, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.02, 0.02, 0.016, 8]} />
        <meshStandardMaterial color="#0F172A" />
      </mesh>
    </group>
  )
}

export function TransitVehicles({ reducedMotion, compact }: TransitVehiclesProps) {
  return (
    <group>
      {/* Bus 1 on Dedicated Cyan Boulevard Priority Lane */}
      <CityBus
        startPos={[-1.6, 0.018, 0.36]}
        axis="x"
        range={[-4.4, 4.4]}
        speed={0.075}
        offset={0.25}
        reducedMotion={reducedMotion}
      />

      {/* Bus 2 on Elevated Overpass */}
      <CityBus
        startPos={[1.8, 0.982, -1.72]}
        rotationY={Math.PI}
        axis="x"
        range={[4.2, -4.2]}
        speed={0.065}
        offset={0.65}
        reducedMotion={reducedMotion}
      />

      {/* Cars along Boulevard & Avenue */}
      <Car
        startPos={[1.8, 0.016, -0.22]}
        rotationY={Math.PI}
        color="#F8FAFC"
        axis="x"
        range={[4.5, -4.5]}
        speed={0.11}
        offset={0.18}
        reducedMotion={reducedMotion}
      />
      <Car
        startPos={[-0.24, 0.016, 1.8]}
        rotationY={-Math.PI / 2}
        color="#38BDF8"
        axis="z"
        range={[-4.2, 4.2]}
        speed={0.095}
        offset={0.42}
        reducedMotion={reducedMotion}
      />

      {!compact && (
        <>
          <Car
            startPos={[0.24, 0.016, -1.6]}
            rotationY={Math.PI / 2}
            color="#6D28D9"
            axis="z"
            range={[4.2, -4.2]}
            speed={0.09}
            offset={0.75}
            reducedMotion={reducedMotion}
          />
          <TwoWheeler
            startPos={[-1.2, 0.016, 0.14]}
            axis="x"
            range={[-4.4, 4.4]}
            speed={0.14}
            offset={0.55}
            reducedMotion={reducedMotion}
          />
          <TwoWheeler
            startPos={[0.38, 0.016, 2.6]}
            rotationY={Math.PI / 2}
            axis="z"
            range={[4.2, -4.2]}
            speed={0.13}
            offset={0.2}
            reducedMotion={reducedMotion}
          />
        </>
      )}

      {/* Always show 1 two-wheeler even on compact viewports */}
      <TwoWheeler
        startPos={[2.2, 0.016, -0.38]}
        rotationY={Math.PI}
        axis="x"
        range={[4.4, -4.4]}
        speed={0.135}
        offset={0.85}
        reducedMotion={reducedMotion}
      />
    </group>
  )
}
