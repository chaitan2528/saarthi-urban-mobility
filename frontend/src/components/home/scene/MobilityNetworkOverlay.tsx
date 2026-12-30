import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Float, Line } from '@react-three/drei'
import * as THREE from 'three'

interface MobilityNetworkOverlayProps {
  reducedMotion: boolean
}

export function MobilityNetworkOverlay({
  reducedMotion,
}: MobilityNetworkOverlayProps) {
  const transitPulseRef = useRef<THREE.Mesh>(null)
  const feederPulseRef = useRef<THREE.Mesh>(null)
  const inclusivePulseRef = useRef<THREE.Mesh>(null)
  const originRingRef = useRef<THREE.Mesh>(null)
  const hubRingRef = useRef<THREE.Mesh>(null)

  // Elevated clearly above road deck so routes remain readable and unobstructed
  const primaryCorridor = useMemo(
    () =>
      new THREE.CatmullRomCurve3([
        new THREE.Vector3(-3.4, 0.42, 0.36),
        new THREE.Vector3(-2.15, 0.56, 0.36),
        new THREE.Vector3(0.05, 0.72, -0.05),
        new THREE.Vector3(2.25, 0.56, -0.36),
        new THREE.Vector3(3.55, 0.42, -0.36),
      ]),
    [],
  )

  const feederArc = useMemo(
    () =>
      new THREE.CatmullRomCurve3([
        new THREE.Vector3(-0.24, 0.42, 3.2),
        new THREE.Vector3(0.05, 0.72, -0.05),
        new THREE.Vector3(0.24, 1.15, -1.72),
        new THREE.Vector3(2.6, 1.15, -1.72),
      ]),
    [],
  )

  const inclusivePath = useMemo(
    () =>
      new THREE.CatmullRomCurve3([
        new THREE.Vector3(1.45, 0.35, 1.95),
        new THREE.Vector3(0.85, 0.92, 0.95),
        new THREE.Vector3(0.05, 0.72, -0.05),
        new THREE.Vector3(-2.15, 0.56, 0.36),
      ]),
    [],
  )

  const primaryPoints = useMemo(
    () =>
      primaryCorridor
        .getPoints(56)
        .map((p) => [p.x, p.y, p.z] as [number, number, number]),
    [primaryCorridor],
  )
  const feederPoints = useMemo(
    () =>
      feederArc
        .getPoints(48)
        .map((p) => [p.x, p.y, p.z] as [number, number, number]),
    [feederArc],
  )
  const inclusivePoints = useMemo(
    () =>
      inclusivePath
        .getPoints(44)
        .map((p) => [p.x, p.y, p.z] as [number, number, number]),
    [inclusivePath],
  )

  useFrame(({ clock }) => {
    if (reducedMotion) return
    const t = clock.getElapsedTime()

    if (transitPulseRef.current) {
      transitPulseRef.current.position.copy(
        primaryCorridor.getPointAt((t * 0.16) % 1),
      )
    }
    if (feederPulseRef.current) {
      feederPulseRef.current.position.copy(
        feederArc.getPointAt((t * 0.13 + 0.35) % 1),
      )
    }
    if (inclusivePulseRef.current) {
      inclusivePulseRef.current.position.copy(
        inclusivePath.getPointAt((t * 0.14 + 0.7) % 1),
      )
    }
    if (originRingRef.current) {
      const s = 1 + Math.sin(t * 2.4) * 0.14
      originRingRef.current.scale.set(s, s, 1)
    }
    if (hubRingRef.current) {
      const s = 1 + Math.cos(t * 2.0) * 0.12
      hubRingRef.current.scale.set(s, s, 1)
    }
  })

  return (
    <group>
      {/* Primary Navy Transit Route */}
      <Line points={primaryPoints} color="#102A43" lineWidth={3.2} />
      {/* Cyan Multimodal Feeder (dashed) */}
      <Line
        points={feederPoints}
        color="#06B6D4"
        lineWidth={2.5}
        dashed
        dashSize={0.22}
        gapSize={0.12}
      />
      {/* Brand Violet Inclusive Connection */}
      <Line points={inclusivePoints} color="#6D28D9" lineWidth={2.8} />

      {/* Animated Route Pulses */}
      <mesh ref={transitPulseRef} position={[0.05, 0.72, -0.05]}>
        <sphereGeometry args={[0.09, 14, 14]} />
        <meshStandardMaterial
          color="#06B6D4"
          emissive="#06B6D4"
          emissiveIntensity={0.65}
        />
      </mesh>
      <mesh ref={feederPulseRef} position={[0.24, 1.15, -1.72]}>
        <sphereGeometry args={[0.075, 14, 14]} />
        <meshStandardMaterial
          color="#38BDF8"
          emissive="#06B6D4"
          emissiveIntensity={0.55}
        />
      </mesh>
      <mesh ref={inclusivePulseRef} position={[0.85, 0.92, 0.95]}>
        <sphereGeometry args={[0.08, 14, 14]} />
        <meshStandardMaterial
          color="#6D28D9"
          emissive="#8B5CF6"
          emissiveIntensity={0.55}
        />
      </mesh>

      {/* Origin Beacon (West Boulevard) */}
      <group position={[-3.4, 0.04, 0.36]}>
        <mesh>
          <cylinderGeometry args={[0.16, 0.2, 0.08, 20]} />
          <meshStandardMaterial color="#102A43" />
        </mesh>
        <mesh position={[0, 0.22, 0]}>
          <cylinderGeometry args={[0.015, 0.015, 0.38, 8]} />
          <meshStandardMaterial color="#102A43" />
        </mesh>
        <mesh position={[0, 0.42, 0]}>
          <sphereGeometry args={[0.09, 14, 14]} />
          <meshStandardMaterial
            color="#06B6D4"
            emissive="#06B6D4"
            emissiveIntensity={0.4}
          />
        </mesh>
        <mesh
          ref={originRingRef}
          rotation={[-Math.PI / 2, 0, 0]}
          position={[0, 0.02, 0]}
        >
          <ringGeometry args={[0.24, 0.34, 24]} />
          <meshBasicMaterial color="#06B6D4" transparent opacity={0.7} />
        </mesh>
      </group>

      {/* Central Hub Ring */}
      <mesh
        ref={hubRingRef}
        rotation={[-Math.PI / 2, 0, 0]}
        position={[0.05, 0.11, -0.1]}
      >
        <ringGeometry args={[0.68, 0.78, 32]} />
        <meshBasicMaterial color="#06B6D4" transparent opacity={0.45} />
      </mesh>

      {/* Destination Beacon (East Boulevard — Brand Violet) */}
      <group position={[3.55, 0.04, -0.36]}>
        <mesh>
          <cylinderGeometry args={[0.16, 0.2, 0.08, 20]} />
          <meshStandardMaterial color="#6D28D9" />
        </mesh>
        <mesh position={[0, 0.22, 0]}>
          <cylinderGeometry args={[0.015, 0.015, 0.38, 8]} />
          <meshStandardMaterial color="#6D28D9" />
        </mesh>
        {reducedMotion ? (
          <mesh position={[0, 0.46, 0]}>
            <octahedronGeometry args={[0.13, 0]} />
            <meshStandardMaterial
              color="#6D28D9"
              emissive="#8B5CF6"
              emissiveIntensity={0.35}
            />
          </mesh>
        ) : (
          <Float speed={2} rotationIntensity={0.2} floatIntensity={0.3}>
            <mesh position={[0, 0.46, 0]}>
              <octahedronGeometry args={[0.13, 0]} />
              <meshStandardMaterial
                color="#6D28D9"
                emissive="#8B5CF6"
                emissiveIntensity={0.35}
              />
            </mesh>
          </Float>
        )}
      </group>
    </group>
  )
}
