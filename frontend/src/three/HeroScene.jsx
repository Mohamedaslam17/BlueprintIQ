import React, { Suspense, useState } from 'react';
import { Canvas } from '@react-three/fiber';
import SceneEnvironment from './core/SceneEnvironment';
import IntelligenceCore3D from './core/IntelligenceCore3D';
import HeroNode3D from './core/HeroNode3D';
import CurvedStream3D from './core/CurvedStream3D';
import CyberFloor from './core/CyberFloor';
import BlueprintIQLifecycleModal from '../components/BlueprintIQLifecycleModal';
import { 
  FileText, 
  Layers, 
  Table, 
  BrainCircuit, 
  Database, 
  Network, 
  ShieldCheck 
} from 'lucide-react';

const NODES_DATA = [
  // Inputs (Left)
  {
    id: 'brd',
    label: 'BRD',
    colorType: 'cyan',
    position: [-7.5, 3.5, -0.6],
    icon: FileText
  },
  {
    id: 'ssa',
    label: 'SSA',
    colorType: 'cyan',
    position: [-8.2, 1.3, 0.0],
    icon: Layers
  },
  {
    id: 'sttm',
    label: 'STTM',
    colorType: 'cyan',
    position: [-7.5, -0.9, 0.6],
    icon: Table
  },
  // Outputs (Right)
  {
    id: 'business',
    label: 'BUSINESS',
    colorType: 'emerald',
    position: [7.5, 3.5, -0.6],
    icon: BrainCircuit
  },
  {
    id: 'modeling',
    label: 'MODELING',
    colorType: 'emerald',
    position: [8.2, 1.3, 0.0],
    icon: Database
  },
  {
    id: 'mapping',
    label: 'MAPPING',
    colorType: 'emerald',
    position: [7.5, -0.9, 0.6],
    icon: Network
  },
  // Final Outcome (Bottom center)
  {
    id: 'readiness',
    label: 'READINESS',
    colorType: 'amber',
    position: [0, -1.6, 2.0],
    icon: ShieldCheck
  }
];

export default function HeroScene() {
  const [hoveredNodeId, setHoveredNodeId] = useState(null);
  const [activeModalNodeId, setActiveModalNodeId] = useState(null);

  const isStreamActive = (nodeId) => {
    return hoveredNodeId === nodeId || activeModalNodeId === nodeId;
  };

  const isStreamDimmed = (nodeId) => {
    const activeTarget = hoveredNodeId || activeModalNodeId;
    return activeTarget && activeTarget !== nodeId;
  };

  return (
    <div style={{ width: '100%', height: '100%', position: 'relative' }}>
      <Canvas style={{ width: '100%', height: '100%' }}>
        <Suspense fallback={null}>
          <SceneEnvironment cameraPos={[0, 0.6, 20.0]}>
            {/* Cyber Floor & Ambient Reflections */}
            <CyberFloor 
              position={[0, -4.5, 0]} 
              hoveredNodeId={hoveredNodeId || activeModalNodeId} 
            />

            {/* Central Intelligence Core */}
            <IntelligenceCore3D 
              position={[0, 1.5, 0]} 
              isHovered={hoveredNodeId === 'core' || activeModalNodeId === 'core'}
            />

            {/* -------------------------------------------------------------
                DATA STREAMS (Inputs -> Core)
                ------------------------------------------------------------- */}
            <CurvedStream3D
              start={[-7.5, 3.5, -0.6]}
              end={[-1.5, 2.4, -0.3]}
              color="#00f0ff"
              archHeight={0.6}
              speed={0.45}
              isHighlighted={isStreamActive('brd')}
              dimmed={isStreamDimmed('brd')}
            />
            <CurvedStream3D
              start={[-8.2, 1.3, 0.0]}
              end={[-1.85, 1.5, 0.0]}
              color="#00f0ff"
              archHeight={0.35}
              speed={0.5}
              isHighlighted={isStreamActive('ssa')}
              dimmed={isStreamDimmed('ssa')}
            />
            <CurvedStream3D
              start={[-7.5, -0.9, 0.6]}
              end={[-1.5, 0.6, 0.3]}
              color="#00f0ff"
              archHeight={0.6}
              speed={0.45}
              isHighlighted={isStreamActive('sttm')}
              dimmed={isStreamDimmed('sttm')}
            />

            {/* -------------------------------------------------------------
                DATA STREAMS (Core -> Outputs)
                ------------------------------------------------------------- */}
            <CurvedStream3D
              start={[1.5, 2.4, -0.3]}
              end={[7.5, 3.5, -0.6]}
              color="#00ff88"
              archHeight={0.6}
              speed={0.45}
              isHighlighted={isStreamActive('business')}
              dimmed={isStreamDimmed('business')}
            />
            <CurvedStream3D
              start={[1.85, 1.5, 0.0]}
              end={[8.2, 1.3, 0.0]}
              color="#00ff88"
              archHeight={0.35}
              speed={0.5}
              isHighlighted={isStreamActive('modeling')}
              dimmed={isStreamDimmed('modeling')}
            />
            <CurvedStream3D
              start={[1.5, 0.6, 0.3]}
              end={[7.5, -0.9, 0.6]}
              color="#00ff88"
              archHeight={0.6}
              speed={0.45}
              isHighlighted={isStreamActive('mapping')}
              dimmed={isStreamDimmed('mapping')}
            />

            {/* -------------------------------------------------------------
                DATA STREAM (Mapping -> Readiness)
                ------------------------------------------------------------- */}
            <CurvedStream3D
              start={[7.5, -0.9, 0.6]}
              end={[0, -1.6, 2.0]}
              color="#ffb700"
              archHeight={0.7}
              speed={0.4}
              isHighlighted={isStreamActive('mapping') || isStreamActive('readiness')}
              dimmed={isStreamDimmed('mapping') && isStreamDimmed('readiness')}
            />

            {/* -------------------------------------------------------------
                ALL 3D HOLOGRAPHIC NODES
                ------------------------------------------------------------- */}
            {NODES_DATA.map((node) => (
              <HeroNode3D
                key={node.id}
                id={node.id}
                position={node.position}
                colorType={node.colorType}
                label={node.label}
                icon={node.icon}
                isHighlighted={hoveredNodeId === node.id || activeModalNodeId === node.id}
                dimmed={
                  (hoveredNodeId && hoveredNodeId !== node.id) ||
                  (activeModalNodeId && activeModalNodeId !== node.id)
                }
                onHover={setHoveredNodeId}
                onClick={(id) => setActiveModalNodeId(id)}
              />
            ))}
          </SceneEnvironment>
        </Suspense>
      </Canvas>

      {/* -------------------------------------------------------------
          INTERACTIVE LIFECYCLE EXPLANATION POPUP (Triggered ONLY on click)
          ------------------------------------------------------------- */}
      {activeModalNodeId && (
        <BlueprintIQLifecycleModal 
          nodeId={activeModalNodeId} 
          onClose={() => setActiveModalNodeId(null)} 
        />
      )}
    </div>
  );
}
