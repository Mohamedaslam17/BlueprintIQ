import React, { useRef, useMemo } from 'react';
import { useFrame } from '@react-three/fiber';
import { QuadraticBezierLine } from '@react-three/drei';
import * as THREE from 'three';

export default function DocumentParticleStream({
  start = [-4.8, 0.2, 0],
  end = [0, 0.2, 0],
  active = true,
  particleCount = 28,
  speed = 0.45
}) {
  const pointsRef = useRef();

  const mid = useMemo(() => {
    return [
      (start[0] + end[0]) / 2,
      (start[1] + end[1]) / 2 + 0.6,
      (start[2] + end[2]) / 2 + 0.3
    ];
  }, [start, end]);

  const curve = useMemo(() => {
    return new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(...start),
      new THREE.Vector3(...mid),
      new THREE.Vector3(...end)
    );
  }, [start, mid, end]);

  // Generate particle parameters (randomized offsets, speeds, jitter)
  const particles = useMemo(() => {
    return Array.from({ length: particleCount }, (_, i) => ({
      offset: i / particleCount,
      speedMult: 0.8 + Math.random() * 0.4,
      size: 0.04 + Math.random() * 0.04,
      jitterX: (Math.random() - 0.5) * 0.18,
      jitterY: (Math.random() - 0.5) * 0.18,
      jitterZ: (Math.random() - 0.5) * 0.18,
      color: i % 4 === 0 ? '#00ff88' : (i % 2 === 0 ? '#00f0ff' : '#ffffff')
    }));
  }, [particleCount]);

  useFrame((state) => {
    if (!pointsRef.current || !active) return;
    const time = state.clock.getElapsedTime() * speed;

    pointsRef.current.children.forEach((child, index) => {
      const p = particles[index];
      const t = (time * p.speedMult + p.offset) % 1;
      const point = curve.getPointAt(t);

      // Add gentle spread/jitter that condenses as particles near the core
      const spreadFactor = Math.sin(t * Math.PI); // max spread at middle, tight at ends
      child.position.set(
        point.x + p.jitterX * spreadFactor,
        point.y + p.jitterY * spreadFactor,
        point.z + p.jitterZ * spreadFactor
      );

      // Scale effect as it enters core
      const scale = p.size * (1 - t * 0.3);
      child.scale.set(scale, scale, scale);
    });
  });

  return (
    <group>
      {/* Soft Luminous Conduit Guide Trails */}
      <QuadraticBezierLine
        start={start}
        end={end}
        mid={mid}
        color="#00f0ff"
        lineWidth={3.0}
        transparent
        opacity={0.15}
        toneMapped={false}
      />
      <QuadraticBezierLine
        start={start}
        end={end}
        mid={mid}
        color="#00f0ff"
        lineWidth={1.2}
        transparent
        opacity={0.35}
        toneMapped={false}
      />

      {/* Floating Deconstructed Ingestion Particles */}
      <group ref={pointsRef}>
        {particles.map((p, i) => (
          <mesh key={i}>
            <sphereGeometry args={[1, 8, 8]} />
            <meshBasicMaterial
              color={p.color}
              transparent
              opacity={0.9}
              toneMapped={false}
            />
          </mesh>
        ))}
      </group>
    </group>
  );
}
