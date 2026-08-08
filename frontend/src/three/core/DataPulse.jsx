import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

export default function DataPulse({ start, end, color = '#00f0ff', active = false, speed = 1 }) {
  const meshRef = useRef();
  
  // Calculate the control point for the bezier curve to match ConnectionLine
  const mid = [
    (start[0] + end[0]) / 2,
    (start[1] + end[1]) / 2 + 1.5, // arch upwards
    (start[2] + end[2]) / 2
  ];

  const curve = React.useMemo(() => {
    return new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(...start),
      new THREE.Vector3(...mid),
      new THREE.Vector3(...end)
    );
  }, [start, mid, end]);

  useFrame((state) => {
    if (!meshRef.current || !active) return;
    
    // Continuous loop from 0 to 1
    const time = (state.clock.getElapsedTime() * speed) % 1; 
    
    const point = curve.getPointAt(time);
    meshRef.current.position.copy(point);
  });

  if (!active) return null;

  return (
    <mesh ref={meshRef}>
      <sphereGeometry args={[0.08, 16, 16]} />
      <meshBasicMaterial color={color} toneMapped={false} />
      {/* Outer glow sphere */}
      <mesh scale={[2, 2, 2]}>
        <sphereGeometry args={[0.08, 16, 16]} />
        <meshBasicMaterial color={color} transparent opacity={0.3} toneMapped={false} />
      </mesh>
    </mesh>
  );
}
