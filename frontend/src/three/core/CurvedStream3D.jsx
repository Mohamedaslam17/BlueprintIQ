import React, { useRef, useMemo } from 'react';
import { useFrame } from '@react-three/fiber';
import { QuadraticBezierLine } from '@react-three/drei';
import * as THREE from 'three';

export default function CurvedStream3D({
  start = [0, 0, 0],
  end = [0, 0, 0],
  customMid = null,
  color = '#00f0ff',
  archHeight = 0.8,
  particleCount = 3,
  speed = 0.22,
  isHighlighted = false,
  dimmed = false
}) {
  const particlesGroupRef = useRef();

  // Compute 3D midpoint
  const mid = useMemo(() => {
    if (customMid) return customMid;
    return [
      (start[0] + end[0]) / 2,
      (start[1] + end[1]) / 2 + archHeight,
      (start[2] + end[2]) / 2 + 0.2
    ];
  }, [start, end, archHeight, customMid]);

  const curve = useMemo(() => {
    return new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(...start),
      new THREE.Vector3(...mid),
      new THREE.Vector3(...end)
    );
  }, [start, mid, end]);

  const particleOffsets = useMemo(() => {
    return Array.from({ length: particleCount }, (_, i) => i / particleCount);
  }, [particleCount]);

  useFrame((state) => {
    if (!particlesGroupRef.current) return;
    const time = state.clock.getElapsedTime() * speed;

    particlesGroupRef.current.children.forEach((child, index) => {
      const t = (time + particleOffsets[index]) % 1;
      const point = curve.getPointAt(t);
      child.position.copy(point);
    });
  });

  const baseOpacity = dimmed ? 0.15 : (isHighlighted ? 0.85 : 0.5);
  const lineWidth = isHighlighted ? 2.4 : 1.4;

  return (
    <group>
      {/* Background Soft Glow Trail */}
      <QuadraticBezierLine
        start={start}
        end={end}
        mid={mid}
        color={color}
        lineWidth={lineWidth * 2}
        transparent
        opacity={isHighlighted ? 0.3 : 0.12}
        toneMapped={false}
      />

      {/* Main Crisp Stream Conduit */}
      <QuadraticBezierLine
        start={start}
        end={end}
        mid={mid}
        color={color}
        lineWidth={lineWidth}
        transparent
        opacity={baseOpacity}
        toneMapped={false}
      />

      {/* Moving Minimal Data Particles */}
      <group ref={particlesGroupRef}>
        {particleOffsets.map((_, i) => (
          <mesh key={i}>
            <sphereGeometry args={[isHighlighted ? 0.075 : 0.055, 10, 10]} />
            <meshBasicMaterial
              color={color}
              transparent
              opacity={dimmed ? 0.25 : (isHighlighted ? 0.95 : 0.8)}
              toneMapped={false}
            />
          </mesh>
        ))}
      </group>
    </group>
  );
}
