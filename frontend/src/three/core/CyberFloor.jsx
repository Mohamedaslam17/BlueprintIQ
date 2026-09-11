import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

export default function CyberFloor({ position = [0, -3.8, 0], hoveredNodeId = null }) {
  const pulseWaveRef = useRef();

  useFrame((state) => {
    const time = state.clock.getElapsedTime();

    // Slower, calmer concentric pulse wave from the central engine
    if (pulseWaveRef.current) {
      const cycle = (time * 0.12) % 1;
      const scale = 1.0 + cycle * 12;
      const opacity = Math.sin(cycle * Math.PI) * 0.15;
      
      pulseWaveRef.current.scale.set(scale, scale, scale);
      pulseWaveRef.current.material.opacity = opacity;
    }
  });

  return (
    <group position={position}>
      {/* -------------------------------------------------------------
          1. MINIMAL PERSPECTIVE CYBER GRID
          ------------------------------------------------------------- */}
      <gridHelper 
        args={[80, 40, '#00f0ff', '#07182c']} 
        position={[0, 0.01, 0]} 
      />

      {/* -------------------------------------------------------------
          2. SLOW AMBIENT PULSE WAVE
          ------------------------------------------------------------- */}
      <mesh 
        ref={pulseWaveRef} 
        rotation={[-Math.PI / 2, 0, 0]} 
        position={[0, 0.02, 0]}
      >
        <ringGeometry args={[0.96, 1.04, 64]} />
        <meshBasicMaterial 
          color="#00f0ff" 
          transparent 
          opacity={0.15} 
          side={THREE.DoubleSide} 
          toneMapped={false}
        />
      </mesh>

      {/* -------------------------------------------------------------
          3. CENTRAL CORE GROUND RING ONLY
          ------------------------------------------------------------- */}
      <group position={[0, 0, 0]}>
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}>
          <ringGeometry args={[3.16, 3.2, 48]} />
          <meshBasicMaterial 
            color="#00f0ff" 
            transparent 
            opacity={hoveredNodeId === 'core' ? 0.75 : 0.2} 
            side={THREE.DoubleSide} 
            toneMapped={false} 
          />
        </mesh>
      </group>
    </group>
  );
}
