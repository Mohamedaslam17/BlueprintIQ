import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

export default function ProcessingCore3D({
  position = [0, 0.2, 0],
  currentStageIndex = 0,
  stageTitle = 'Ingesting BRD...',
  isComplete = false
}) {
  const outerSphereRef = useRef();
  const innerOctaRef = useRef();
  const ring1Ref = useRef();
  const ring2Ref = useRef();
  const ring3Ref = useRef();
  const pulseWaveRef = useRef();

  useFrame((state) => {
    const time = state.clock.getElapsedTime();

    // Stately organic rotation
    if (outerSphereRef.current) {
      outerSphereRef.current.rotation.y = time * 0.18;
      outerSphereRef.current.rotation.x = Math.sin(time * 0.4) * 0.08;
    }

    // High energy inner core counter-rotation
    if (innerOctaRef.current) {
      innerOctaRef.current.rotation.y = -time * 0.35;
      innerOctaRef.current.rotation.z = Math.cos(time * 0.5) * 0.2;
      const pulseScale = 0.85 + Math.sin(time * 4) * 0.05;
      innerOctaRef.current.scale.set(pulseScale, pulseScale, pulseScale);
    }

    // Dynamic orbital rings
    if (ring1Ref.current) {
      ring1Ref.current.rotation.z = time * 0.25;
      ring1Ref.current.rotation.x = Math.PI / 4 + Math.sin(time * 0.6) * 0.15;
    }
    if (ring2Ref.current) {
      ring2Ref.current.rotation.z = -time * 0.2;
      ring2Ref.current.rotation.y = Math.PI / 3 + Math.cos(time * 0.5) * 0.15;
    }
    if (ring3Ref.current) {
      ring3Ref.current.rotation.x = time * 0.15;
      ring3Ref.current.rotation.y = -time * 0.3;
    }

    // Continuous radial absorption pulse wave expanding outward
    if (pulseWaveRef.current) {
      const p = (time * 0.8) % 1;
      pulseWaveRef.current.scale.set(1 + p * 1.6, 1 + p * 1.6, 1 + p * 1.6);
      pulseWaveRef.current.material.opacity = (1 - p) * 0.4;
    }
  });

  const coreColor = isComplete ? '#00ff88' : '#00f0ff';
  const emissiveColor = isComplete ? '#00ff88' : '#00aaff';

  return (
    <group position={position}>
      {/* -------------------------------------------------------------
          CYBERNETIC BASE REFLECTOR
          ------------------------------------------------------------- */}
      <group position={[0, -3.2, 0]}>
        <mesh position={[0, 0, 0]}>
          <cylinderGeometry args={[2.0, 2.3, 0.15, 32]} />
          <meshStandardMaterial color="#040914" roughness={0.7} metalness={0.6} />
        </mesh>
        <mesh position={[0, 0.1, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[1.9, 0.025, 16, 48]} />
          <meshBasicMaterial color={coreColor} transparent opacity={0.6} toneMapped={false} />
        </mesh>
        <mesh position={[0, 1.4, 0]}>
          <cylinderGeometry args={[0.04, 0.1, 2.6, 16]} />
          <meshBasicMaterial color={coreColor} transparent opacity={0.15} toneMapped={false} />
        </mesh>
      </group>

      {/* -------------------------------------------------------------
          OUTER WIREFRAME INTELLIGENCE SPHERE
          ------------------------------------------------------------- */}
      <mesh ref={outerSphereRef}>
        <sphereGeometry args={[1.75, 28, 18]} />
        <meshPhysicalMaterial
          color={coreColor}
          emissive={emissiveColor}
          emissiveIntensity={0.4}
          wireframe
          transparent
          opacity={0.4}
          toneMapped={false}
        />
      </mesh>

      {/* -------------------------------------------------------------
          EXPANDING RADIAL PULSE WAVE
          ------------------------------------------------------------- */}
      <mesh ref={pulseWaveRef}>
        <sphereGeometry args={[1.4, 16, 16]} />
        <meshBasicMaterial
          color={coreColor}
          wireframe
          transparent
          opacity={0.3}
          toneMapped={false}
        />
      </mesh>

      {/* -------------------------------------------------------------
          INNER CRYSTALLINE DATA OCTAHEDRON / CORE
          ------------------------------------------------------------- */}
      <mesh ref={innerOctaRef} scale={[0.85, 0.85, 0.85]}>
        <octahedronGeometry args={[1.15, 1]} />
        <meshPhysicalMaterial
          color="#06182c"
          emissive={coreColor}
          emissiveIntensity={0.6}
          roughness={0.1}
          metalness={0.9}
          transmission={0.8}
          transparent
          opacity={0.75}
          toneMapped={false}
        />
      </mesh>

      {/* -------------------------------------------------------------
          3 AXIS ORBITAL ENERGY RINGS
          ------------------------------------------------------------- */}
      <group ref={ring1Ref}>
        <mesh>
          <torusGeometry args={[2.1, 0.02, 16, 64]} />
          <meshBasicMaterial color={coreColor} transparent opacity={0.4} toneMapped={false} />
        </mesh>
      </group>

      <group ref={ring2Ref}>
        <mesh>
          <torusGeometry args={[2.35, 0.018, 16, 64]} />
          <meshBasicMaterial color="#38bdf8" transparent opacity={0.3} toneMapped={false} />
        </mesh>
      </group>

      <group ref={ring3Ref}>
        <mesh>
          <torusGeometry args={[2.6, 0.015, 16, 64]} />
          <meshBasicMaterial color={isComplete ? '#00ff88' : '#0077ff'} transparent opacity={0.25} toneMapped={false} />
        </mesh>
      </group>

      {/* Point lights for core brilliance */}
      <pointLight color={coreColor} intensity={3.8} distance={16} />
      <pointLight color="#38bdf8" intensity={2.0} distance={10} />

      {/* -------------------------------------------------------------
          FLOATING CORE BRANDING & TELEMETRY
          ------------------------------------------------------------- */}
      <Html position={[0, 2.75, 0.3]} center zIndexRange={[60, 0]}>
        <div style={{
          textAlign: 'center',
          userSelect: 'none',
          pointerEvents: 'none',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          whiteSpace: 'nowrap'
        }}>
          <div style={{
            fontSize: '18px',
            fontWeight: '900',
            letterSpacing: '4px',
            color: '#ffffff',
            textShadow: `0 0 16px ${isComplete ? 'rgba(0, 255, 136, 0.95)' : 'rgba(0, 240, 255, 0.95)'}`,
            lineHeight: 1.1
          }}>
            BLUEPRINTIQ
          </div>
          <div style={{
            fontSize: '11px',
            fontWeight: '800',
            letterSpacing: '2.5px',
            color: isComplete ? '#00ff88' : '#38bdf8',
            marginTop: '2px',
            textShadow: `0 0 10px ${isComplete ? 'rgba(0, 255, 136, 0.8)' : 'rgba(56, 189, 248, 0.8)'}`,
            textTransform: 'uppercase'
          }}>
            INTELLIGENCE CORE
          </div>
          <div style={{
            fontSize: '9px',
            fontWeight: '700',
            letterSpacing: '1px',
            color: 'rgba(148, 163, 184, 0.9)',
            marginTop: '2px',
            textTransform: 'uppercase',
            background: 'rgba(3, 10, 24, 0.8)',
            padding: '2px 8px',
            borderRadius: '10px',
            border: '1px solid rgba(255,255,255,0.1)'
          }}>
            ENGINE v2.4 // {isComplete ? 'SYNTHESIS COMPLETE' : 'ACTIVE INGESTION'}
          </div>
        </div>
      </Html>
    </group>
  );
}
