import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

export default function IntelligenceNode3D({
  position = [5, 2, 0],
  title = 'REQUIREMENTS',
  subtitle = 'Functional & Non-Functional',
  metric = '14 Extracted',
  status = 'pending', // 'pending' | 'active' | 'resolved'
  icon = 'req'
}) {
  const meshRef = useRef();
  const ringRef = useRef();

  useFrame((state) => {
    const time = state.clock.getElapsedTime();
    if (meshRef.current) {
      if (status === 'active') {
        meshRef.current.rotation.y = time * 0.8;
        meshRef.current.rotation.x = Math.sin(time * 2) * 0.15;
      } else if (status === 'resolved') {
        meshRef.current.rotation.y = time * 0.25;
      } else {
        meshRef.current.rotation.y = time * 0.08;
      }
    }

    if (ringRef.current && (status === 'active' || status === 'resolved')) {
      ringRef.current.rotation.z = time * 0.6;
    }
  });

  const isResolved = status === 'resolved';
  const isActive = status === 'active';

  const themeColor = isResolved 
    ? '#00ff88' 
    : (isActive ? '#ffb700' : '#38bdf8');

  const baseOpacity = isResolved ? 0.95 : (isActive ? 0.85 : 0.35);

  return (
    <group position={position}>
      {/* -------------------------------------------------------------
          NODE 3D CRYSTAL / CYBER GEOMETRY
          ------------------------------------------------------------- */}
      <mesh ref={meshRef}>
        <octahedronGeometry args={[0.55, 0]} />
        <meshPhysicalMaterial
          color={isResolved ? '#003b22' : (isActive ? '#2b2100' : '#061324')}
          emissive={themeColor}
          emissiveIntensity={isResolved ? 0.8 : (isActive ? 0.9 : 0.2)}
          roughness={0.2}
          metalness={0.8}
          transparent
          opacity={baseOpacity}
          wireframe={!isResolved && !isActive}
          toneMapped={false}
        />
      </mesh>

      {/* Outer Wireframe Box/Prism Rim */}
      <mesh>
        <boxGeometry args={[1.3, 1.3, 1.3]} />
        <meshBasicMaterial
          color={themeColor}
          wireframe
          transparent
          opacity={isResolved ? 0.5 : (isActive ? 0.7 : 0.15)}
          toneMapped={false}
        />
      </mesh>

      {/* Orbiting Ring (Active or Resolved) */}
      {(isActive || isResolved) && (
        <group ref={ringRef}>
          <mesh rotation={[Math.PI / 3, 0, 0]}>
            <torusGeometry args={[0.9, 0.018, 16, 32]} />
            <meshBasicMaterial
              color={themeColor}
              transparent
              opacity={isActive ? 0.9 : 0.5}
              toneMapped={false}
            />
          </mesh>
        </group>
      )}

      {/* Point light for active/resolved nodes */}
      {(isActive || isResolved) && (
        <pointLight color={themeColor} intensity={isActive ? 2.5 : 1.6} distance={6} />
      )}

      {/* -------------------------------------------------------------
          FLOATING HTML INTELLIGENCE NODE CARD
          ------------------------------------------------------------- */}
      <Html position={[0, -0.95, 0.2]} center zIndexRange={[50, 0]}>
        <div style={{
          background: isResolved 
            ? 'rgba(3, 24, 16, 0.92)' 
            : (isActive ? 'rgba(28, 20, 4, 0.92)' : 'rgba(3, 10, 24, 0.75)'),
          backdropFilter: 'blur(8px)',
          border: `1px solid ${isResolved ? 'rgba(0, 255, 136, 0.7)' : (isActive ? 'rgba(255, 183, 0, 0.8)' : 'rgba(56, 189, 248, 0.2)')}`,
          borderRadius: '6px',
          padding: '6px 12px',
          boxShadow: isResolved 
            ? '0 0 16px rgba(0, 255, 136, 0.25)' 
            : (isActive ? '0 0 18px rgba(255, 183, 0, 0.3)' : 'none'),
          whiteSpace: 'nowrap',
          textAlign: 'center',
          userSelect: 'none',
          pointerEvents: 'none',
          minWidth: '130px',
          transition: 'all 0.3s ease'
        }}>
          <div style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '6px',
            marginBottom: '2px'
          }}>
            <span style={{
              width: '6px',
              height: '6px',
              borderRadius: '50%',
              background: themeColor,
              boxShadow: `0 0 8px ${themeColor}`,
              display: 'inline-block'
            }} />
            <span style={{
              fontSize: '11px',
              fontWeight: '800',
              letterSpacing: '1px',
              color: '#ffffff',
              textTransform: 'uppercase'
            }}>
              {title}
            </span>
          </div>

          <div style={{
            fontSize: '9px',
            color: isResolved ? '#6ee7b7' : (isActive ? '#fde047' : '#64748b'),
            fontWeight: '600'
          }}>
            {isResolved ? metric : (isActive ? 'ANALYZING...' : 'QUEUED')}
          </div>
        </div>
      </Html>
    </group>
  );
}
