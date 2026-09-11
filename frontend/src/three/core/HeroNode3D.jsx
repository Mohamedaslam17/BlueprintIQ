import React, { useRef, useState } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

const COLOR_MAP = {
  cyan: { primary: '#00f0ff', glow: 'rgba(0, 240, 255, 0.5)', bg: 'rgba(0, 240, 255, 0.12)' },
  emerald: { primary: '#00ff88', glow: 'rgba(0, 255, 136, 0.5)', bg: 'rgba(0, 255, 136, 0.12)' },
  amber: { primary: '#ffb700', glow: 'rgba(255, 183, 0, 0.6)', bg: 'rgba(255, 183, 0, 0.15)' }
};

export default function HeroNode3D({
  id,
  position = [0, 0, 0],
  colorType = 'cyan', // 'cyan' | 'emerald' | 'amber'
  label = '',
  icon: IconComponent,
  isHighlighted = false,
  dimmed = false,
  onHover,
  onClick
}) {
  const meshGroupRef = useRef();
  const innerRef = useRef();
  const ringRef = useRef();
  const [localHovered, setLocalHovered] = useState(false);

  const colors = COLOR_MAP[colorType] || COLOR_MAP.cyan;
  const active = localHovered || isHighlighted;

  const targetScale = active ? 1.2 : 1.0;
  const targetElevate = active ? 0.15 : 0;
  const opacity = dimmed ? 0.35 : (active ? 0.95 : 0.75);

  useFrame((state) => {
    if (!meshGroupRef.current) return;
    const time = state.clock.getElapsedTime();

    // Floating animation relative to its parent group
    meshGroupRef.current.position.y = targetElevate + Math.sin(time * 1.5 + position[0]) * 0.05;

    // Smooth scaling on hover/active
    meshGroupRef.current.scale.lerp(
      new THREE.Vector3(targetScale, targetScale, targetScale),
      0.1
    );

    // Inner core rotation
    if (innerRef.current) {
      innerRef.current.rotation.y = time * 0.4;
      innerRef.current.rotation.x = time * 0.25;
    }

    // Subtle ring spin
    if (ringRef.current) {
      ringRef.current.rotation.z = time * 0.3;
    }
  });

  const handlePointerOver = (e) => {
    e.stopPropagation();
    setLocalHovered(true);
    document.body.style.cursor = 'pointer';
    if (onHover) onHover(id);
  };

  const handlePointerOut = (e) => {
    e.stopPropagation();
    setLocalHovered(false);
    document.body.style.cursor = 'auto';
    if (onHover) onHover(null);
  };

  const handleClick = (e) => {
    e.stopPropagation();
    if (onClick) onClick(id);
  };

  return (
    <group position={[position[0], position[1], position[2]]}>
      {/* -------------------------------------------------------------
          NODE 3D CRYSTAL MESH
          ------------------------------------------------------------- */}
      <group
        ref={meshGroupRef}
        onPointerOver={handlePointerOver}
        onPointerOut={handlePointerOut}
        onClick={handleClick}
      >
        {/* Outer wireframe faceted crystal */}
        <mesh>
          <octahedronGeometry args={[0.75, 0]} />
          <meshPhysicalMaterial
            color={colors.primary}
            emissive={colors.primary}
            emissiveIntensity={active ? 1.5 : 0.4}
            wireframe
            transparent
            opacity={opacity}
            toneMapped={false}
          />
        </mesh>

        {/* Inner solid glowing facet */}
        <mesh ref={innerRef} scale={[0.5, 0.5, 0.5]}>
          <octahedronGeometry args={[0.75, 0]} />
          <meshPhysicalMaterial
            color={colors.primary}
            emissive={colors.primary}
            emissiveIntensity={active ? 2.5 : 1.0}
            roughness={0.1}
            metalness={0.9}
            transparent
            opacity={active ? 0.9 : 0.65}
            toneMapped={false}
          />
        </mesh>

        {/* Orbiting halo ring */}
        <mesh ref={ringRef} rotation={[Math.PI / 3, 0, 0]}>
          <torusGeometry args={[1.05, 0.02, 16, 32]} />
          <meshBasicMaterial
            color={colors.primary}
            transparent
            opacity={active ? 0.85 : 0.35}
            toneMapped={false}
          />
        </mesh>

        {/* Point light for node glow */}
        <pointLight
          color={colors.primary}
          intensity={active ? 2.2 : 0.8}
          distance={6}
        />

        {/* -------------------------------------------------------------
            HOLOGRAPHIC HTML BADGE (Only name / label, clickable)
            ------------------------------------------------------------- */}
        <Html position={[0, -0.95, 0.15]} center zIndexRange={[60, 0]}>
          <div
            onClick={handleClick}
            style={{
              display: 'flex',
              alignItems: 'center',
              userSelect: 'none',
              cursor: 'pointer',
              whiteSpace: 'nowrap',
              transition: 'transform 0.25s cubic-bezier(0.2, 0.8, 0.2, 1)',
              transform: active ? 'scale(1.1)' : 'scale(1.0)',
              opacity: dimmed ? 0.35 : 1.0
            }}
          >
            {/* Clean Compact Badge */}
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '7px',
                background: active
                  ? 'linear-gradient(135deg, rgba(8, 22, 44, 0.95), rgba(4, 12, 26, 0.98))'
                  : 'linear-gradient(135deg, rgba(6, 16, 32, 0.85), rgba(3, 9, 20, 0.92))',
                border: active
                  ? `1.5px solid ${colors.primary}`
                  : `1px solid rgba(255, 255, 255, 0.14)`,
                boxShadow: active
                  ? `0 0 16px ${colors.glow}, 0 4px 18px rgba(0, 0, 0, 0.7)`
                  : '0 3px 10px rgba(0, 0, 0, 0.5)',
                borderRadius: '7px',
                padding: '5px 10px',
                backdropFilter: 'blur(8px)'
              }}
            >
              {/* Icon Disc */}
              {IconComponent && (
                <div
                  style={{
                    width: '20px',
                    height: '20px',
                    borderRadius: '5px',
                    background: colors.bg,
                    border: `1px solid ${colors.primary}60`,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: colors.primary
                  }}
                >
                  <IconComponent size={12} />
                </div>
              )}

              {/* Node Name Only */}
              <span
                style={{
                  fontSize: '12px',
                  fontWeight: '800',
                  letterSpacing: '1px',
                  color: '#ffffff'
                }}
              >
                {label}
              </span>
            </div>
          </div>
        </Html>
      </group>
    </group>
  );
}
