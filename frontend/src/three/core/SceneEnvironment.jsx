import React from 'react';
import { useFrame } from '@react-three/fiber';
import { PerspectiveCamera, OrbitControls, Bounds } from '@react-three/drei';
import { EffectComposer, Bloom } from '@react-three/postprocessing';
import SceneLighting from './SceneLighting';

function MouseParallax({ factor = 0.25, initialY = 0.2 }) {
  useFrame((state) => {
    // Subtle, gentle mouse parallax
    const targetX = state.pointer.x * factor;
    const targetY = initialY + state.pointer.y * (factor * 0.4);
    
    state.camera.position.x += (targetX - state.camera.position.x) * 0.02;
    state.camera.position.y += (targetY - state.camera.position.y) * 0.02;
  });
  return null;
}

export default function SceneEnvironment({ 
  children, 
  cameraPos = [0, 0.2, 13.2], 
  useBounds = false,
  fov = 42
}) {
  return (
    <>
      <color attach="background" args={['#000000']} />
      <fog attach="fog" args={['#000000', 16, 50]} />
      
      <SceneLighting />
      
      <PerspectiveCamera makeDefault position={cameraPos} fov={fov} />
      
      <OrbitControls 
        enablePan={false} 
        enableZoom={true} 
        minDistance={5} 
        maxDistance={28}
        maxPolarAngle={Math.PI / 2 - 0.05}
        minPolarAngle={0.1}
        dampingFactor={0.05}
        makeDefault
      />

      <MouseParallax factor={0.25} initialY={cameraPos[1]} />
      
      {/* Refined, minimal bloom */}
      <EffectComposer disableNormalPass>
        <Bloom 
          luminanceThreshold={0.55} 
          luminanceSmoothing={0.9} 
          height={300} 
          opacity={0.9} 
          intensity={0.75}
        />
      </EffectComposer>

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
