import React, { useRef, useState } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

const THEME_COLORS = {
  cyan: {
    primary: '#00f0ff',
    secondary: '#38bdf8',
    glow: 'rgba(0, 240, 255, 0.5)',
    bg: 'rgba(0, 240, 255, 0.12)',
    border: 'rgba(0, 240, 255, 0.35)'
  },
  emerald: {
    primary: '#00ff88',
    secondary: '#4ade80',
    glow: 'rgba(0, 255, 136, 0.5)',
    bg: 'rgba(0, 255, 136, 0.12)',
    border: 'rgba(0, 255, 136, 0.35)'
  },
  amber: {
    primary: '#ffb700',
    secondary: '#fde047',
    glow: 'rgba(255, 183, 0, 0.55)',
    bg: 'rgba(255, 183, 0, 0.12)',
    border: 'rgba(255, 183, 0, 0.35)'
  }
};

/**
 * Pure 3D Holographic Stage Symbols
 */
function HolographicStageSymbol({ color, iconType, active }) {
  const emissiveIntensity = active ? 0.85 : 0.45;

  return (
    <group scale={[1.0, 1.0, 1.0]}>
      {/* 01 BRD: 3D Document / Requirement Paper Sheet Symbol */}
      {iconType === 'document' && (
        <group scale={[1.0, 1.0, 1.0]}>
          {/* Main Document Plate */}
          <mesh>
            <boxGeometry args={[0.9, 1.2, 0.05]} />
            <meshPhysicalMaterial
              color="#061830"
              emissive={color}
              emissiveIntensity={emissiveIntensity}
              roughness={0.1}
              metalness={0.8}
              transparent
              opacity={0.85}
              toneMapped={false}
            />
          </mesh>
          {/* Glowing Border Edge */}
          <mesh scale={[1.02, 1.02, 1.02]}>
            <boxGeometry args={[0.9, 1.2, 0.05]} />
            <meshBasicMaterial color={color} wireframe transparent opacity={0.85} toneMapped={false} />
          </mesh>
          {/* Document Content Lines */}
          <mesh position={[0, 0.3, 0.035]}>
            <boxGeometry args={[0.6, 0.06, 0.02]} />
            <meshBasicMaterial color="#ffffff" toneMapped={false} />
          </mesh>
          <mesh position={[0, 0.1, 0.035]}>
            <boxGeometry args={[0.6, 0.06, 0.02]} />
            <meshBasicMaterial color={color} toneMapped={false} />
          </mesh>
          <mesh position={[-0.1, -0.1, 0.035]}>
            <boxGeometry args={[0.4, 0.06, 0.02]} />
            <meshBasicMaterial color={color} toneMapped={false} />
          </mesh>
          <mesh position={[-0.1, -0.3, 0.035]}>
            <boxGeometry args={[0.4, 0.06, 0.02]} />
            <meshBasicMaterial color={color} toneMapped={false} />
          </mesh>
        </group>
      )}

      {/* 02 SSA: 3D Database Cylinder Stack Symbol */}
      {iconType === 'database' && (
        <group scale={[1.0, 1.0, 1.0]}>
          {/* Cylinder 1 (Top) */}
          <mesh position={[0, 0.36, 0]}>
            <cylinderGeometry args={[0.5, 0.5, 0.18, 32]} />
            <meshPhysicalMaterial
              color="#061830"
              emissive={color}
              emissiveIntensity={emissiveIntensity * 1.2}
              roughness={0.15}
              metalness={0.9}
              transparent
              opacity={0.9}
              toneMapped={false}
            />
          </mesh>
          {/* Cylinder 2 (Middle) */}
          <mesh position={[0, 0, 0]}>
            <cylinderGeometry args={[0.5, 0.5, 0.18, 32]} />
            <meshPhysicalMaterial
              color="#061830"
              emissive={color}
              emissiveIntensity={emissiveIntensity}
              roughness={0.15}
              metalness={0.9}
              transparent
              opacity={0.9}
              toneMapped={false}
            />
          </mesh>
          {/* Cylinder 3 (Bottom) */}
          <mesh position={[0, -0.36, 0]}>
            <cylinderGeometry args={[0.5, 0.5, 0.18, 32]} />
            <meshPhysicalMaterial
              color="#061830"
              emissive={color}
              emissiveIntensity={emissiveIntensity * 0.9}
              roughness={0.15}
              metalness={0.9}
              transparent
              opacity={0.9}
              toneMapped={false}
            />
          </mesh>
        </group>
      )}

      {/* 03 STTM: 3D Mapping / Network Node Tree Symbol */}
      {iconType === 'network' && (
        <group scale={[1.0, 1.0, 1.0]}>
          {/* Central Top Node */}
          <mesh position={[0, 0.28, 0]}>
            <sphereGeometry args={[0.22, 20, 20]} />
            <meshPhysicalMaterial color={color} emissive={color} emissiveIntensity={emissiveIntensity * 1.5} toneMapped={false} />
          </mesh>
          {/* Left Node */}
          <mesh position={[-0.38, -0.25, 0]}>
            <sphereGeometry args={[0.16, 16, 16]} />
            <meshPhysicalMaterial color={color} emissive={color} emissiveIntensity={emissiveIntensity * 1.2} toneMapped={false} />
          </mesh>
          {/* Right Node */}
          <mesh position={[0.38, -0.25, 0]}>
            <sphereGeometry args={[0.16, 16, 16]} />
            <meshPhysicalMaterial color={color} emissive={color} emissiveIntensity={emissiveIntensity * 1.2} toneMapped={false} />
          </mesh>
          {/* Connecting Tubes */}
          <mesh position={[-0.19, 0.015, 0]} rotation={[0, 0, -Math.PI / 3.8]}>
            <cylinderGeometry args={[0.03, 0.03, 0.58, 12]} />
            <meshBasicMaterial color="#ffffff" toneMapped={false} />
          </mesh>
          <mesh position={[0.19, 0.015, 0]} rotation={[0, 0, Math.PI / 3.8]}>
            <cylinderGeometry args={[0.03, 0.03, 0.58, 12]} />
            <meshBasicMaterial color="#ffffff" toneMapped={false} />
          </mesh>
        </group>
      )}

      {/* 04 PROJECT READINESS: 3D Shield & Checkmark Symbol */}
      {iconType === 'shield' && (
        <group scale={[1.0, 1.0, 1.0]}>
          <mesh rotation={[0, 0, Math.PI]}>
            <coneGeometry args={[0.55, 0.8, 5]} />
            <meshPhysicalMaterial
              color="#221804"
              emissive={color}
              emissiveIntensity={emissiveIntensity * 1.3}
              roughness={0.15}
              metalness={0.9}
              transparent
              opacity={0.9}
              toneMapped={false}
            />
          </mesh>
          <group position={[0, 0, 0.28]} scale={[0.65, 0.65, 0.65]}>
            <mesh position={[-0.12, -0.05, 0]} rotation={[0, 0, -Math.PI / 4]}>
              <boxGeometry args={[0.08, 0.25, 0.04]} />
              <meshBasicMaterial color="#ffffff" toneMapped={false} />
            </mesh>
            <mesh position={[0.08, 0.05, 0]} rotation={[0, 0, Math.PI / 4]}>
              <boxGeometry args={[0.08, 0.45, 0.04]} />
              <meshBasicMaterial color="#ffffff" toneMapped={false} />
            </mesh>
          </group>
        </group>
      )}
    </group>
  );
}

export default function StagePedestalNode({
  code = 'BRD',
  colorType = null,
  iconType = 'document',
  position = [0, 0, 0],
  status = 'LOCKED',
  isHighlighted = false,
  dimmed = false,
  onHover,
  onClick
}) {
  const meshGroupRef = useRef();
  const symbolRef = useRef();
  const ringRef = useRef();
  const [hovered, setHovered] = useState(false);

  // Dynamic status color:
  // - Completed: Green ('emerald')
  // - Current: Yellow ('amber')
  // - Before starting (Locked/Pending): Blue ('cyan')
  const resolvedColorType = (() => {
    if (colorType) return colorType;
    const s = (status || '').toUpperCase();
    if (s === 'COMPLETED') return 'emerald';
    if (s === 'CURRENT' || s === 'IN_PROGRESS') return 'amber';
    return 'cyan';
  })();

  const colors = THEME_COLORS[resolvedColorType] || THEME_COLORS.cyan;
  const active = hovered || isHighlighted;

  const targetScale = active ? 1.1 : 1.0;
  const targetElevate = active ? 0.12 : 0;

  useFrame((state) => {
    if (!meshGroupRef.current) return;
    const time = state.clock.getElapsedTime();

    // Gentle floating animation centered at position[1]
    meshGroupRef.current.position.y = position[1] + targetElevate + Math.sin(time * 0.8 + position[0]) * 0.04;

    // Smooth scaling on hover
    meshGroupRef.current.scale.lerp(new THREE.Vector3(targetScale, targetScale, targetScale), 0.08);

    // Subtle 3D symbol rotation
    if (symbolRef.current) {
      symbolRef.current.rotation.y = Math.sin(time * 0.5 + position[0]) * 0.18;
      symbolRef.current.rotation.x = Math.cos(time * 0.4) * 0.06;
    }

    // Gentle halo ring rotation
    if (ringRef.current) {
      ringRef.current.rotation.z = time * 0.06;
    }
  });

  const handlePointerOver = (e) => {
    e.stopPropagation();
    setHovered(true);
    document.body.style.cursor = 'pointer';
    if (onHover) onHover(code.toLowerCase());
  };

  const handlePointerOut = (e) => {
    e.stopPropagation();
    setHovered(false);
    document.body.style.cursor = 'auto';
    if (onHover) onHover(null);
  };

  const handleClick = (e) => {
    e.stopPropagation();
    if (onClick) onClick(code.toLowerCase());
  };

  return (
    <group position={[position[0], 0, position[2]]}>
      {/* -------------------------------------------------------------
          PURE 3D HOLOGRAPHIC STAGE SYMBOL (Direct Line Anchor Centered)
          ------------------------------------------------------------- */}
      <group
        ref={meshGroupRef}
        onPointerOver={handlePointerOver}
        onPointerOut={handlePointerOut}
        onClick={handleClick}
      >
        {/* Floating 3D Symbol (Centered exactly at node origin) */}
        <group ref={symbolRef} position={[0, 0, 0]}>
          <HolographicStageSymbol
            color={colors.primary}
            iconType={iconType}
            active={active}
          />
        </group>

        {/* Orbiting Halo Ring */}
        <mesh ref={ringRef} position={[0, 0, 0]} rotation={[Math.PI / 2.8, 0, 0]}>
          <torusGeometry args={[1.15, 0.015, 16, 48]} />
          <meshBasicMaterial color={colors.primary} transparent opacity={active ? 0.8 : 0.4} toneMapped={false} />
        </mesh>

        {/* Soft Point Light */}
        <pointLight color={colors.primary} intensity={active ? 2.2 : 1.2} distance={6} />

        {/* -------------------------------------------------------------
            MINIMAL STAGE CODE ONLY (No numbers, no full forms)
            ------------------------------------------------------------- */}
        <Html position={[0, -0.95, 0.2]} center zIndexRange={[60, 0]}>
          <div
            onClick={handleClick}
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              userSelect: 'none',
              cursor: 'pointer',
              whiteSpace: 'nowrap',
              transform: active ? 'scale(1.08)' : 'scale(1.0)',
              transition: 'all 0.2s cubic-bezier(0.2, 0.8, 0.2, 1)',
              opacity: dimmed ? 0.4 : 1.0
            }}
          >
            {/* Main Stage Code Only */}
            <span
              style={{
                fontSize: '15px',
                fontWeight: '900',
                letterSpacing: '2px',
                color: '#ffffff',
                textShadow: `0 0 12px ${colors.glow}, 0 2px 6px rgba(0,0,0,0.9)`,
                lineHeight: 1.0,
                textTransform: 'uppercase',
                fontFamily: 'monospace, system-ui, sans-serif'
              }}
            >
              {code}
            </span>
          </div>
        </Html>
      </group>
    </group>
  );
}
