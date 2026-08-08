import React, { Suspense, useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import SceneEnvironment from './core/SceneEnvironment';
import WorkflowNode from './core/WorkflowNode';
import ConnectionLine from './core/ConnectionLine';
import DataPulse from './core/DataPulse';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

function IntelligenceCore({ position = [0, 0, 0] }) {
  const meshGroupRef = useRef();
  
  useFrame((state) => {
    const time = state.clock.getElapsedTime();
    meshGroupRef.current.rotation.y = time * 0.2;
    meshGroupRef.current.rotation.x = Math.sin(time * 0.5) * 0.1;
    meshGroupRef.current.position.y = position[1] + Math.sin(time * 1.5) * 0.15;
  });

  return (
    <group position={position}>
      {/* Decorative Pedestal for the Core */}
      <mesh position={[0, -2, 0]}>
        <cylinderGeometry args={[2.5, 3, 0.4, 32]} />
        <meshStandardMaterial color="#050a12" roughness={0.8} metalness={0.2} />
      </mesh>
      <mesh position={[0, -1.8, 0]}>
        <cylinderGeometry args={[2.2, 2.5, 0.2, 32]} />
        <meshPhysicalMaterial color="#112244" transparent opacity={0.7} roughness={0.1} transmission={0.5} />
      </mesh>
      <mesh position={[0, -1.7, 0]}>
        <torusGeometry args={[2.3, 0.05, 16, 64]} />
        <meshBasicMaterial color="#00f0ff" transparent opacity={0.5} />
      </mesh>

      <group ref={meshGroupRef}>
        {/* Core Geometry */}
        <mesh>
          <icosahedronGeometry args={[1.5, 1]} />
          <meshPhysicalMaterial 
            color="#00f0ff" 
            emissive="#00f0ff"
            emissiveIntensity={0.6}
            wireframe 
            transparent 
            opacity={0.8} 
            toneMapped={false}
          />
        </mesh>
        
        <mesh scale={[0.7, 0.7, 0.7]}>
          <icosahedronGeometry args={[1.5, 2]} />
          <meshPhysicalMaterial 
            color="#0077ff" 
            transparent 
            opacity={0.6} 
            roughness={0.1}
            transmission={1}
            thickness={2}
          />
        </mesh>
        
        <pointLight color="#00f0ff" intensity={2} distance={15} />

        <Html position={[0, -3.5, 0]} center zIndexRange={[100, 0]}>
          <div style={{ textAlign: 'center', color: 'white', textShadow: '0 0 10px #00f0ff', pointerEvents: 'none' }}>
            <h2 style={{ fontSize: '20px', letterSpacing: '4px', margin: 0 }}>BLUEPRINTIQ CORE</h2>
            <p style={{ fontSize: '10px', color: '#8b9bb4', textTransform: 'uppercase', marginTop: '4px' }}>
              Intelligence Engine
            </p>
          </div>
        </Html>
      </group>
    </group>
  );
}

// Wrapper to simplify connection mapping
function CoreConnection({ start, end, color }) {
  return (
    <>
      <ConnectionLine start={start} end={end} color={color} isCompleted={true} />
      <DataPulse start={start} end={end} color={color} active={true} speed={0.4} />
    </>
  );
}

export default function HeroScene() {
  // Define positions using vertical (Y-axis) spacing to prevent HTML label overlap
  const CORE_POS = [0, 2, -2];
  
  // Inputs (Left) - Stacked diagonally
  const BRD_POS = [-10, 8, -4];
  const SSA_POS = [-11, 3, 0];
  const STTM_POS = [-10, -2, 4];
  
  // Outputs (Right) - Stacked diagonally
  const BIZ_POS = [10, 8, -4];
  const DATA_POS = [11, 3, 0];
  const MAP_POS = [10, -2, 4];
  
  // Final Outcome (Bottom center)
  const READY_POS = [0, -4, 6];

  return (
    <Canvas style={{ width: '100%', height: '100%' }}>
      <Suspense fallback={null}>
        {/* Removed Bounds to prevent the extreme zoom-out issue. Fixed camera position instead. */}
        <SceneEnvironment cameraPos={[0, 4, 25]} useBounds={false}>
          
          {/* Central Engine */}
          <IntelligenceCore position={CORE_POS} />

          {/* INPUT ARTIFACTS */}
          <WorkflowNode position={BRD_POS} status="AVAILABLE" label="BRD" subtitle="Business Requirements" step="1" />
          <WorkflowNode position={SSA_POS} status="AVAILABLE" label="SSA" subtitle="Source System Analysis" step="2" />
          <WorkflowNode position={STTM_POS} status="AVAILABLE" label="STTM" subtitle="Source-to-Target Mapping" step="3" />

          {/* Data flowing from Inputs to Core */}
          <CoreConnection start={BRD_POS} end={CORE_POS} color="#00f0ff" />
          <CoreConnection start={SSA_POS} end={CORE_POS} color="#00f0ff" />
          <CoreConnection start={STTM_POS} end={CORE_POS} color="#00f0ff" />

          {/* INTELLIGENCE OUTPUTS */}
          <WorkflowNode position={BIZ_POS} status="COMPLETED" label="BUSINESS" subtitle="Analysis Report" step="A" />
          <WorkflowNode position={DATA_POS} status="COMPLETED" label="MODELING" subtitle="Data Model Review" step="B" />
          <WorkflowNode position={MAP_POS} status="COMPLETED" label="MAPPING" subtitle="Validation Report" step="C" />

          {/* Data flowing from Core to Outputs */}
          <CoreConnection start={CORE_POS} end={BIZ_POS} color="#00ff88" />
          <CoreConnection start={CORE_POS} end={DATA_POS} color="#00ff88" />
          <CoreConnection start={CORE_POS} end={MAP_POS} color="#00ff88" />

          {/* FINAL OUTCOME */}
          <WorkflowNode position={READY_POS} status="CURRENT" label="READINESS" subtitle="Project Readiness" step="✓" />

          {/* Data flowing from Outputs to Final Readiness */}
          <CoreConnection start={BIZ_POS} end={READY_POS} color="#00f0ff" />
          <CoreConnection start={DATA_POS} end={READY_POS} color="#00f0ff" />
          <CoreConnection start={MAP_POS} end={READY_POS} color="#00f0ff" />

        </SceneEnvironment>
      </Suspense>
    </Canvas>
  );
}
