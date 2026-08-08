import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

export default function NodePedestal({ position = [0,0,0], color = '#00f0ff', isCurrent = false, isLocked = false }) {
  const outerRingRef = useRef();
  const innerRingRef = useRef();
  
  const emissiveIntensity = isCurrent ? 1.5 : (isLocked ? 0.1 : 0.5);
  const opacity = isLocked ? 0.3 : 0.8;

  useFrame((state) => {
    const time = state.clock.getElapsedTime();
    if (outerRingRef.current) {
      outerRingRef.current.rotation.y = time * (isCurrent ? 0.2 : 0.05);
    }
    if (innerRingRef.current) {
      innerRingRef.current.rotation.y = -time * (isCurrent ? 0.3 : 0.1);
    }
  });

  return (
    <group position={position}>
      {/* Lowest Base Level */}
      <mesh position={[0, -0.4, 0]}>
        <cylinderGeometry args={[2.5, 2.8, 0.2, 32]} />
        <meshStandardMaterial color="#050a12" roughness={0.8} metalness={0.2} />
      </mesh>

      {/* Main Base Cylinder */}
      <mesh position={[0, -0.2, 0]}>
        <cylinderGeometry args={[2.2, 2.5, 0.3, 32]} />
        <meshStandardMaterial color="#0a1222" roughness={0.3} metalness={0.8} />
      </mesh>

      {/* Top Glass/Tech surface */}
      <mesh position={[0, -0.05, 0]}>
        <cylinderGeometry args={[2.0, 2.2, 0.1, 32]} />
        <meshPhysicalMaterial 
          color="#112244" 
          transparent 
          opacity={0.7} 
          roughness={0.1}
          metalness={0.9}
          transmission={0.5}
        />
      </mesh>

      {/* Outer Rotating Glowing Ring */}
      <mesh ref={outerRingRef} position={[0, -0.05, 0]}>
        <torusGeometry args={[2.1, 0.03, 16, 64]} />
        <meshBasicMaterial 
          color={color} 
          transparent 
          opacity={opacity}
          toneMapped={false}
        />
      </mesh>

      {/* Inner Rotating Glowing Ring */}
      <mesh ref={innerRingRef} position={[0, 0, 0]}>
        <torusGeometry args={[1.5, 0.05, 16, 64]} />
        <meshStandardMaterial 
          color={color} 
          emissive={color} 
          emissiveIntensity={emissiveIntensity} 
          transparent
          opacity={opacity}
          toneMapped={false} 
        />
      </mesh>

      {/* Center glowing pad */}
      <mesh position={[0, 0, 0]}>
        <cylinderGeometry args={[1.0, 1.0, 0.05, 32]} />
        <meshBasicMaterial 
          color={color} 
          transparent 
          opacity={opacity * 0.5}
          toneMapped={false}
        />
      </mesh>

      {/* Illumination from the pedestal upward */}
      {(!isLocked) && (
        <pointLight 
          position={[0, 0.5, 0]} 
          color={color} 
          intensity={isCurrent ? 1.5 : 0.5} 
          distance={4} 
        />
      )}
    </group>
  );
}
