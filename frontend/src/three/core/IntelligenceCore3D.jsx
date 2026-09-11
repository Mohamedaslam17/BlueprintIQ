import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

export default function IntelligenceCore3D({ 
  position = [0, 1.5, 0], 
  isHovered = false, 
  onClick 
}) {
  const outerSphereRef = useRef();
  const innerCoreRef = useRef();
  const ring1Ref = useRef();
  const ring2Ref = useRef();

  useFrame((state) => {
    const time = state.clock.getElapsedTime();

    // Slow organic rotation of wireframe sphere
    if (outerSphereRef.current) {
      outerSphereRef.current.rotation.y = time * 0.15;
      outerSphereRef.current.rotation.x = Math.sin(time * 0.3) * 0.08;
    }

    // Counter-rotation of inner core
    if (innerCoreRef.current) {
      innerCoreRef.current.rotation.y = -time * 0.25;
      innerCoreRef.current.rotation.z = Math.cos(time * 0.4) * 0.15;
    }

    // Dynamic orbital rings
    if (ring1Ref.current) {
      ring1Ref.current.rotation.z = time * 0.2;
      ring1Ref.current.rotation.x = Math.PI / 4 + Math.sin(time * 0.5) * 0.1;
    }
    if (ring2Ref.current) {
      ring2Ref.current.rotation.z = -time * 0.18;
      ring2Ref.current.rotation.y = Math.PI / 3 + Math.cos(time * 0.4) * 0.1;
    }
  });

  return (
    <group position={position}>
      {/* -------------------------------------------------------------
          GROUND PEDESTAL COLUMN (Floor at y = -4.5 from scene origin)
          ------------------------------------------------------------- */}
      <group position={[0, -5.9, 0]}>
        {/* Deep base platform */}
        <mesh position={[0, 0.2, 0]}>
          <cylinderGeometry args={[2.2, 2.6, 0.35, 32]} />
          <meshStandardMaterial color="#040914" roughness={0.7} metalness={0.4} />
        </mesh>
        
        {/* Glowing ring disc */}
        <mesh position={[0, 0.42, 0]}>
          <cylinderGeometry args={[1.8, 2.1, 0.12, 32]} />
          <meshPhysicalMaterial 
            color="#081b33" 
            emissive="#00f0ff" 
            emissiveIntensity={0.3} 
            roughness={0.2} 
          />
        </mesh>
        
        {/* Outer neon border ring */}
        <mesh position={[0, 0.5, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[1.9, 0.035, 16, 48]} />
          <meshBasicMaterial color="#00f0ff" transparent opacity={0.6} toneMapped={false} />
        </mesh>

        {/* Vertical laser beacon to core bottom */}
        <mesh position={[0, 2.4, 0]}>
          <cylinderGeometry args={[0.06, 0.12, 3.8, 16]} />
          <meshBasicMaterial color="#00f0ff" transparent opacity={0.25} toneMapped={false} />
        </mesh>
      </group>

      {/* -------------------------------------------------------------
          CENTRAL WIREFRAME INTELLIGENCE SPHERE
          ------------------------------------------------------------- */}
      <mesh ref={outerSphereRef}>
        <sphereGeometry args={[1.85, 32, 20]} />
        <meshPhysicalMaterial
          color="#00f0ff"
          emissive="#00f0ff"
          emissiveIntensity={0.5}
          wireframe
          transparent
          opacity={0.45}
          toneMapped={false}
        />
      </mesh>

      {/* -------------------------------------------------------------
          INNER CRYSTALLINE DATA OCTAHEDRON
          ------------------------------------------------------------- */}
      <mesh ref={innerCoreRef} scale={[0.85, 0.85, 0.85]}>
        <octahedronGeometry args={[1.2, 1]} />
        <meshPhysicalMaterial
          color="#0077ff"
          emissive="#00f0ff"
          emissiveIntensity={0.4}
          roughness={0.15}
          metalness={0.8}
          transmission={0.85}
          transparent
          opacity={0.7}
          toneMapped={false}
        />
      </mesh>

      {/* -------------------------------------------------------------
          ORBITAL CYAN / BLUE ENERGY RINGS
          ------------------------------------------------------------- */}
      <group ref={ring1Ref}>
        <mesh>
          <torusGeometry args={[2.3, 0.025, 16, 64]} />
          <meshBasicMaterial color="#00f0ff" transparent opacity={0.35} toneMapped={false} />
        </mesh>
      </group>

      <group ref={ring2Ref}>
        <mesh>
          <torusGeometry args={[2.6, 0.02, 16, 64]} />
          <meshBasicMaterial color="#0077ff" transparent opacity={0.25} toneMapped={false} />
        </mesh>
      </group>

      {/* Point lights for core illumination */}
      <pointLight color="#00f0ff" intensity={3.5} distance={18} />
      <pointLight color="#0077ff" intensity={2.0} distance={12} />

      {/* -------------------------------------------------------------
          TOP FOREGROUND LABELS (Positioned cleanly higher above the sphere)
          ------------------------------------------------------------- */}
      <Html position={[0, 2.9, 0.4]} center zIndexRange={[50, 0]}>
        <div 
          onClick={onClick}
          className="core-title-wrapper"
          style={{
            textAlign: 'center',
            userSelect: 'none',
            cursor: 'default',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            whiteSpace: 'nowrap',
            transition: 'all 0.35s ease',
            padding: '8px 16px',
            borderRadius: '12px'
          }}
        >
          <style>{`
            .core-title-wrapper {
              pointer-events: auto;
            }
            .core-title-main {
              font-size: 22.5px;
              font-weight: 900;
              letter-spacing: 5.5px;
              color: #ffffff;
              text-shadow: 0 0 18px rgba(0, 240, 255, 0.95), 0 0 36px rgba(0, 240, 255, 0.6), 0 0 54px rgba(0, 240, 255, 0.3);
              line-height: 1.1;
              animation: coreTitleBreathe 4.5s infinite ease-in-out;
              transition: all 0.3s ease;
            }
            .core-title-sub {
              font-size: 13px;
              font-weight: 800;
              letter-spacing: 3.2px;
              color: #38bdf8;
              margin-top: 3px;
              text-shadow: 0 0 14px rgba(56, 189, 248, 0.95), 0 0 28px rgba(0, 240, 255, 0.5);
              text-transform: uppercase;
              animation: coreSubLuminous 4.5s infinite ease-in-out;
              transition: all 0.3s ease;
            }
            .core-title-engine {
              font-size: 10.5px;
              font-weight: 700;
              letter-spacing: 2px;
              color: rgba(186, 230, 253, 0.9);
              margin-top: 3px;
              text-transform: uppercase;
              text-shadow: 0 0 8px rgba(0, 240, 255, 0.35);
              transition: all 0.3s ease;
            }
            .core-title-wrapper:hover .core-title-main {
              color: #ffffff;
              text-shadow: 0 0 24px rgba(0, 240, 255, 1), 0 0 48px rgba(0, 240, 255, 0.8), 0 0 72px rgba(0, 168, 255, 0.5);
              transform: scale(1.02);
            }
            .core-title-wrapper:hover .core-title-sub {
              color: #00f0ff;
              text-shadow: 0 0 18px rgba(0, 240, 255, 1), 0 0 36px rgba(0, 240, 255, 0.7);
              letter-spacing: 3.6px;
            }
            .core-title-wrapper:hover .core-title-engine {
              color: #ffffff;
              text-shadow: 0 0 12px rgba(0, 240, 255, 0.6);
            }
            @keyframes coreTitleBreathe {
              0%, 100% {
                text-shadow: 0 0 16px rgba(0, 240, 255, 0.85), 0 0 32px rgba(0, 240, 255, 0.45);
              }
              50% {
                text-shadow: 0 0 22px rgba(0, 240, 255, 1), 0 0 44px rgba(0, 240, 255, 0.7), 0 0 60px rgba(0, 168, 255, 0.4);
              }
            }
            @keyframes coreSubLuminous {
              0%, 100% {
                text-shadow: 0 0 12px rgba(56, 189, 248, 0.85), 0 0 24px rgba(0, 240, 255, 0.4);
                letter-spacing: 3.2px;
              }
              50% {
                text-shadow: 0 0 18px rgba(56, 189, 248, 1), 0 0 32px rgba(0, 240, 255, 0.65);
                letter-spacing: 3.4px;
              }
            }
          `}</style>
          <div className="core-title-main">
            BLUEPRINTIQ
          </div>
          <div className="core-title-sub">
            INTELLIGENCE CORE
          </div>
          <div className="core-title-engine">
            Pre-Development Engine
          </div>
        </div>
      </Html>
    </group>
  );
}
