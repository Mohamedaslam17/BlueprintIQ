import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { PerspectiveCamera, OrbitControls, Bounds } from '@react-three/drei';
import { EffectComposer, Bloom } from '@react-three/postprocessing';
import SceneLighting from './SceneLighting';
import * as THREE from 'three';

function MouseParallax({ factor = 0.5 }) {
  useFrame((state) => {
    // Subtle mouse parallax
    const targetX = (state.pointer.x * factor);
    const targetY = (state.pointer.y * factor);
    
    // Smooth interpolation
    state.camera.position.x += (targetX - state.camera.position.x) * 0.02;
    state.camera.position.y += (targetY - state.camera.position.y) * 0.02;
    
    // Ensure camera always looks towards the center roughly, 
    // but we let OrbitControls handle the main lookAt if active.
    // By keeping the update subtle, we don't fight OrbitControls too much.
  });
  return null;
}

export default function SceneEnvironment({ children, cameraPos = [0, 5, 20], useBounds = true }) {
  return (
    <>
      <color attach="background" args={['#050b14']} />
      <fog attach="fog" args={['#050b14', 15, 60]} />
      
      <SceneLighting />
      
      <PerspectiveCamera makeDefault position={cameraPos} fov={45} />
      
      <OrbitControls 
        enablePan={false} 
        enableZoom={true} 
        minDistance={5} 
        maxDistance={50}
        maxPolarAngle={Math.PI / 2 - 0.05} // don't go below floor
        minPolarAngle={0}
        dampingFactor={0.05}
        makeDefault
      />

      <MouseParallax factor={1} />
      
      {/* Post Processing for the "glow" effect */}
      <EffectComposer disableNormalPass>
        <Bloom 
          luminanceThreshold={0.3} 
          luminanceSmoothing={0.9} 
          height={300} 
          opacity={1.2} 
          intensity={1.5}
        />
      </EffectComposer>

      {/* Decorative Floor Grid */}
      <gridHelper args={[100, 100, '#1a3355', '#0a1222']} position={[0, -2, 0]} />

      {/* Wrapping children in Bounds for responsive framing if requested */}
      {useBounds ? (
        <Bounds fit clip observe margin={1.2} damping={6}>
          {children}
        </Bounds>
      ) : (
        children
      )}
    </>
  );
}
