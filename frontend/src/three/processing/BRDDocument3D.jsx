import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

export default function BRDDocument3D({
  position = [-6.0, 0.2, 0],
  fileName = 'Business_Requirements_Document.docx',
  fileSize = null,
  isActive = true
}) {
  const groupRef = useRef();
  const glowMeshRef = useRef();

  useFrame((state) => {
    const time = state.clock.getElapsedTime();
    if (groupRef.current) {
      // Gentle hovering levitation
      groupRef.current.position.y = position[1] + Math.sin(time * 1.5) * 0.12;
      groupRef.current.rotation.y = 0.28 + Math.sin(time * 0.8) * 0.05;
      groupRef.current.rotation.z = -0.05 + Math.cos(time * 1.2) * 0.02;
    }

    if (glowMeshRef.current) {
      glowMeshRef.current.material.opacity = 0.35 + Math.sin(time * 3.0) * 0.15;
    }
  });

  return (
    <group ref={groupRef} position={position} rotation={[0.08, 0.28, -0.05]}>
      {/* -------------------------------------------------------------
          MAIN 3D HOLOGRAPHIC DOCUMENT SLAB
          ------------------------------------------------------------- */}
      {/* Outer Glow Halo Box */}
      <mesh ref={glowMeshRef} position={[0, 0, 0]}>
        <boxGeometry args={[2.5, 3.4, 0.12]} />
        <meshBasicMaterial
          color="#00f0ff"
          transparent
          opacity={0.3}
          wireframe
          toneMapped={false}
        />
      </mesh>

      {/* Main Glass Document Body */}
      <mesh position={[0, 0, 0]}>
        <boxGeometry args={[2.4, 3.3, 0.08]} />
        <meshPhysicalMaterial
          color="#06182c"
          emissive="#004488"
          emissiveIntensity={0.4}
          roughness={0.15}
          metalness={0.8}
          transmission={0.8}
          transparent
          opacity={0.88}
          toneMapped={false}
        />
      </mesh>

      {/* Holographic Border Rim */}
      <mesh position={[0, 0, 0.05]}>
        <planeGeometry args={[2.4, 3.3]} />
        <meshBasicMaterial
          color="#00f0ff"
          wireframe
          transparent
          opacity={0.6}
          toneMapped={false}
        />
      </mesh>

      {/* -------------------------------------------------------------
          SIMULATED HOLOGRAPHIC DOCUMENT TEXT LINES
          ------------------------------------------------------------- */}
      <group position={[-0.9, 1.1, 0.06]}>
        {/* Header line */}
        <mesh position={[0.4, 0, 0]}>
          <planeGeometry args={[1.0, 0.1]} />
          <meshBasicMaterial color="#00f0ff" transparent opacity={0.9} toneMapped={false} />
        </mesh>
        
        {/* Paragraph lines */}
        {[-0.3, -0.55, -0.8, -1.05, -1.4, -1.65, -1.9, -2.15].map((yOffset, idx) => (
          <mesh key={idx} position={[0.9, yOffset, 0]}>
            <planeGeometry args={[idx % 2 === 0 ? 1.8 : 1.4, 0.045]} />
            <meshBasicMaterial
              color={idx % 3 === 0 ? "#00ff88" : "#38bdf8"}
              transparent
              opacity={0.65}
              toneMapped={false}
            />
          </mesh>
        ))}

        {/* Small Data Chip Graphic in corner */}
        <mesh position={[1.4, 0.05, 0]}>
          <planeGeometry args={[0.35, 0.35]} />
          <meshBasicMaterial color="#00f0ff" transparent opacity={0.7} toneMapped={false} />
        </mesh>
      </group>

      {/* Floating Laser Scan Line sweeping down document */}
      <ScanLine />

      {/* -------------------------------------------------------------
          FLOATING HTML DOCUMENT BADGE
          ------------------------------------------------------------- */}
      <Html position={[0, 2.3, 0.2]} center zIndexRange={[60, 0]}>
        <div style={{
          background: 'rgba(3, 10, 24, 0.88)',
          backdropFilter: 'blur(10px)',
          border: '1px solid rgba(0, 240, 255, 0.6)',
          borderRadius: '8px',
          padding: '8px 14px',
          boxShadow: '0 0 20px rgba(0, 240, 255, 0.25)',
          whiteSpace: 'nowrap',
          textAlign: 'center',
          userSelect: 'none',
          pointerEvents: 'none'
        }}>
          <div style={{
            fontSize: '9px',
            fontWeight: '800',
            letterSpacing: '1.5px',
            color: '#00f0ff',
            textTransform: 'uppercase',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: '6px'
          }}>
            <span style={{
              display: 'inline-block',
              width: '6px',
              height: '6px',
              borderRadius: '50%',
              background: '#00ff88',
              boxShadow: '0 0 8px #00ff88'
            }} />
            SOURCE ARTIFACT
          </div>
          <div style={{
            fontSize: '12px',
            fontWeight: '700',
            color: '#ffffff',
            marginTop: '2px',
            maxWidth: '180px',
            overflow: 'hidden',
            textOverflow: 'ellipsis'
          }}>
            {fileName}
          </div>
          {fileSize && (
            <div style={{
              fontSize: '10px',
              color: '#94a3b8',
              marginTop: '1px'
            }}>
              {(fileSize / (1024 * 1024)).toFixed(2)} MB • INGESTING
            </div>
          )}
        </div>
      </Html>
    </group>
  );
}

function ScanLine() {
  const lineRef = useRef();

  useFrame((state) => {
    const time = state.clock.getElapsedTime();
    if (lineRef.current) {
      // Sweeps from y = 1.5 to y = -1.5 repeatedly
      const progress = (time * 0.9) % 1;
      lineRef.current.position.y = 1.5 - progress * 3.0;
    }
  });

  return (
    <group ref={lineRef} position={[0, 0, 0.07]}>
      <mesh>
        <planeGeometry args={[2.35, 0.04]} />
        <meshBasicMaterial color="#00ffff" transparent opacity={0.85} toneMapped={false} />
      </mesh>
      {/* Laser glow band */}
      <mesh position={[0, 0, -0.01]}>
        <planeGeometry args={[2.35, 0.2]} />
        <meshBasicMaterial color="#00f0ff" transparent opacity={0.25} toneMapped={false} />
      </mesh>
    </group>
  );
}
