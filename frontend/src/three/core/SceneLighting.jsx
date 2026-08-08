import React from 'react';

export default function SceneLighting() {
  return (
    <>
      {/* Ambient light for base visibility */}
      <ambientLight intensity={0.15} color="#446688" />
      
      {/* Key directional light to provide depth and shadows */}
      <directionalLight 
        position={[5, 10, 5]} 
        intensity={0.6} 
        color="#ffffff" 
        castShadow 
      />
      
      {/* Cool fill light from the opposite side */}
      <directionalLight 
        position={[-5, 5, -5]} 
        intensity={0.3} 
        color="#00f0ff" 
      />
      
      {/* Dramatic spotlight from above/behind */}
      <spotLight 
        position={[0, 15, -5]} 
        intensity={0.8} 
        angle={0.6} 
        penumbra={0.8} 
        color="#00f0ff" 
      />
    </>
  );
}
