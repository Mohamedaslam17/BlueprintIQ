import React, { useRef, useState } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import NodePedestal from './NodePedestal';
import * as THREE from 'three';

const STATUS_COLORS = {
  AVAILABLE: '#00f0ff',
  CURRENT: '#00f0ff',
  LOCKED: '#ffaa00',
  COMPLETED: '#00ff88'
};

export default function WorkflowNode({ 
  position = [0, 0, 0], 
  status = 'LOCKED', 
  label = '', 
  subtitle = '',
  step = 1 
}) {
  const meshGroupRef = useRef();
  const innerCoreRef = useRef();
  const [hovered, setHovered] = useState(false);
  
  const color = STATUS_COLORS[status] || STATUS_COLORS.LOCKED;
  const isCurrent = status === 'CURRENT';
  const isLocked = status === 'LOCKED';
  
  // Visual properties based on state and hover
  const targetScale = hovered ? 1.15 : (isCurrent ? 1.05 : 1);
  const opacity = isLocked ? 0.2 : (hovered ? 0.9 : 0.7);
  const emissiveIntensity = hovered ? 2 : (isCurrent ? 1.5 : (isLocked ? 0.2 : 0.8));

  useFrame((state) => {
    if (!meshGroupRef.current) return;
    
    const time = state.clock.getElapsedTime();
    
    // Smooth hover scaling
    meshGroupRef.current.scale.lerp(new THREE.Vector3(targetScale, targetScale, targetScale), 0.1);
    
    // Floating animation (more active if current or hovered)
    const floatSpeed = isCurrent || hovered ? 2 : 1;
    const floatHeight = isCurrent || hovered ? 0.15 : 0.05;
    meshGroupRef.current.position.y = 1.8 + Math.sin(time * floatSpeed) * floatHeight;
    
    // Rotation
    meshGroupRef.current.rotation.y += (isCurrent ? 0.01 : 0.005);
    
    // Inner core counter-rotation
    if (innerCoreRef.current) {
      innerCoreRef.current.rotation.y -= 0.02;
      innerCoreRef.current.rotation.x = Math.sin(time) * 0.2;
    }
  });

  return (
    <group position={position}>
      {/* Pedestal */}
      <NodePedestal position={[0, 0, 0]} color={color} isCurrent={isCurrent} isLocked={isLocked} />
      
      {/* Node Crystal Group */}
      <group 
        ref={meshGroupRef}
        onPointerOver={(e) => { e.stopPropagation(); setHovered(true); document.body.style.cursor = 'pointer'; }}
        onPointerOut={(e) => { setHovered(false); document.body.style.cursor = 'auto'; }}
      >
        {/* Outer Crystal Shell */}
        <mesh>
          <octahedronGeometry args={[1, 0]} />
          <meshPhysicalMaterial 
            color={color}
            emissive={color}
            emissiveIntensity={emissiveIntensity * 0.3}
            transparent
            opacity={opacity}
            roughness={0.1}
            metalness={0.5}
            transmission={0.9}
            thickness={1}
            toneMapped={false}
          />
        </mesh>
        
        {/* Wireframe Edge structure */}
        <mesh scale={[1.02, 1.02, 1.02]}>
          <octahedronGeometry args={[1, 0]} />
          <meshBasicMaterial 
            color={color} 
            wireframe 
            transparent 
            opacity={isLocked ? 0.2 : (hovered ? 0.8 : 0.4)} 
            toneMapped={false}
          />
        </mesh>

        {/* Inner Glowing Core */}
        {!isLocked && (
          <mesh ref={innerCoreRef} scale={[0.4, 0.4, 0.4]}>
            <icosahedronGeometry args={[1, 0]} />
            <meshBasicMaterial 
              color="#ffffff" 
              transparent 
              opacity={hovered ? 1 : 0.8} 
              toneMapped={false} 
            />
          </mesh>
        )}

        {/* HTML Tooltip / Label */}
        <Html position={[0, -2.5, 0]} center zIndexRange={[100, 0]}>
          <div style={{
            textAlign: 'center',
            color: 'white',
            pointerEvents: 'none',
            textShadow: hovered ? `0 0 15px ${color}` : `0 0 8px ${color}`,
            width: '250px',
            opacity: isLocked && !hovered ? 0.5 : 1,
            transition: 'all 0.3s ease',
            transform: hovered ? 'translateY(5px) scale(1.05)' : 'none'
          }}>
            <div style={{ 
              fontSize: '28px', 
              fontWeight: '900',
              fontFamily: 'monospace',
              color: color,
              opacity: 0.8,
              marginBottom: '2px'
            }}>
              0{step}
            </div>
            <div style={{ 
              fontSize: '18px', 
              fontWeight: '700',
              letterSpacing: '2px',
              textTransform: 'uppercase',
              color: '#ffffff'
            }}>
              {label}
            </div>
            <div style={{ 
              fontSize: '11px', 
              opacity: 0.7,
              marginTop: '6px',
              textTransform: 'uppercase',
              letterSpacing: '1px',
              background: 'rgba(0,0,0,0.4)',
              padding: '4px 8px',
              borderRadius: '12px',
              border: `1px solid ${color}40`,
              display: 'inline-block'
            }}>
              {subtitle}
            </div>
          </div>
        </Html>
      </group>
    </group>
  );
}
