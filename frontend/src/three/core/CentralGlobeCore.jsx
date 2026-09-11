import React, { useRef, useMemo } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

export default function CentralGlobeCore({
  position = [0, 0.8, 0],
  projectName = 'Active Project',
  domain = 'Enterprise Data',
  isHovered = false,
  onClick
}) {
  const globeWireRef = useRef();
  const globePointsRef = useRef();
  const innerCoreRef = useRef();

  // Minimal particle distribution around the sphere
  const { particlePositions, particleCount } = useMemo(() => {
    const count = 180;
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      const phi = Math.acos(1 - 2 * (i + 0.5) / count);
      const theta = Math.PI * (1 + Math.sqrt(5)) * i;
      const radius = 2.0;

      pos[i * 3] = radius * Math.sin(phi) * Math.cos(theta);
      pos[i * 3 + 1] = radius * Math.sin(phi) * Math.sin(theta);
      pos[i * 3 + 2] = radius * Math.cos(phi);
    }
    return { particlePositions: pos, particleCount: count };
  }, []);

  useFrame((state) => {
    const time = state.clock.getElapsedTime();

    // Gentle, stately organic rotation
    if (globeWireRef.current) {
      globeWireRef.current.rotation.y = time * 0.04;
    }
    if (globePointsRef.current) {
      globePointsRef.current.rotation.y = time * 0.04;
    }

    // Very subtle counter-rotation of inner core
    if (innerCoreRef.current) {
      innerCoreRef.current.rotation.y = -time * 0.06;
    }
  });

  return (
    <group position={position}>
      {/* -------------------------------------------------------------
          MULTI-TIERED CYBER PEDESTAL BASE (Minimal & Clean)
          ------------------------------------------------------------- */}
      <group position={[0, -2.8, 0]}>
        {/* Tier 1: Broad Lowest Base Cylinder */}
        <mesh position={[0, -0.28, 0]}>
          <cylinderGeometry args={[3.0, 3.3, 0.22, 48]} />
          <meshStandardMaterial color="#030814" roughness={0.8} metalness={0.5} />
        </mesh>

        {/* Tier 2: Middle Platform */}
        <mesh position={[0, -0.08, 0]}>
          <cylinderGeometry args={[2.5, 2.8, 0.18, 48]} />
          <meshStandardMaterial color="#061224" roughness={0.4} metalness={0.8} />
        </mesh>

        {/* Tier 3: Glowing Disc Surface */}
        <mesh position={[0, 0.08, 0]}>
          <cylinderGeometry args={[2.1, 2.35, 0.12, 48]} />
          <meshPhysicalMaterial
            color="#08203e"
            emissive="#00f0ff"
            emissiveIntensity={0.25}
            roughness={0.2}
            metalness={0.9}
          />
        </mesh>

        {/* Subtle neon rim rings */}
        <mesh position={[0, -0.16, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[3.02, 0.02, 16, 64]} />
          <meshBasicMaterial color="#00f0ff" transparent opacity={0.45} toneMapped={false} />
        </mesh>
        <mesh position={[0, 0.02, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[2.52, 0.025, 16, 64]} />
          <meshBasicMaterial color="#00f0ff" transparent opacity={0.65} toneMapped={false} />
        </mesh>
        <mesh position={[0, 0.14, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[2.12, 0.03, 16, 64]} />
          <meshBasicMaterial color="#00f0ff" transparent opacity={0.85} toneMapped={false} />
        </mesh>

        {/* Soft vertical light pillar */}
        <mesh position={[0, 1.3, 0]}>
          <cylinderGeometry args={[0.05, 0.12, 2.4, 16]} />
          <meshBasicMaterial color="#00f0ff" transparent opacity={0.12} toneMapped={false} />
        </mesh>
      </group>

      {/* -------------------------------------------------------------
          CENTRAL HOLOGRAPHIC GLOBE (Clean & Minimal)
          ------------------------------------------------------------- */}
      {/* Outer Wireframe Latitude/Longitude Grid */}
      <mesh ref={globeWireRef}>
        <sphereGeometry args={[2.0, 24, 16]} />
        <meshPhysicalMaterial
          color="#00f0ff"
          emissive="#00f0ff"
          emissiveIntensity={0.35}
          wireframe
          transparent
          opacity={0.28}
          toneMapped={false}
        />
      </mesh>

      {/* Surface Particle Cloud */}
      <points ref={globePointsRef}>
        <bufferGeometry>
          <bufferAttribute
            attach="attributes-position"
            count={particleCount}
            array={particlePositions}
            itemSize={3}
          />
        </bufferGeometry>
        <pointsMaterial
          size={0.045}
          color="#00f0ff"
          transparent
          opacity={0.7}
          blending={THREE.AdditiveBlending}
          toneMapped={false}
        />
      </points>

      {/* Inner Glowing Core */}
      <mesh ref={innerCoreRef} scale={[0.8, 0.8, 0.8]}>
        <sphereGeometry args={[1.7, 24, 24]} />
        <meshPhysicalMaterial
          color="#002b5c"
          emissive="#0088ff"
          emissiveIntensity={0.3}
          roughness={0.2}
          metalness={0.7}
          transmission={0.85}
          transparent
          opacity={0.5}
          toneMapped={false}
        />
      </mesh>

      {/* Point lights for refined illumination */}
      <pointLight color="#00f0ff" intensity={2.8} distance={14} />
      <pointLight color="#0284c7" intensity={1.5} distance={10} />

      {/* -------------------------------------------------------------
          CENTRAL FLOATING PROJECT TYPOGRAPHY (Minimal & Sharp)
          ------------------------------------------------------------- */}
      <Html position={[0, 0.05, 0.3]} center zIndexRange={[60, 0]}>
        <div
          onClick={onClick}
          style={{
            textAlign: 'center',
            userSelect: 'none',
            pointerEvents: 'none',
            cursor: 'default',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            whiteSpace: 'nowrap'
          }}
        >
          {/* Dynamic Project Title */}
          <div
            style={{
              fontSize: '22px',
              fontWeight: '900',
              letterSpacing: '3px',
              color: '#ffffff',
              textShadow: '0 0 16px rgba(0, 240, 255, 0.9), 0 2px 6px rgba(0,0,0,0.8)',
              lineHeight: 1.1,
              textTransform: 'uppercase'
            }}
          >
            {projectName || 'BLUEPRINTIQ'}
          </div>
        </div>
      </Html>
    </group>
  );
}
