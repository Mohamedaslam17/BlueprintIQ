import React, { Suspense, useState } from 'react';
import { Canvas } from '@react-three/fiber';
import SceneEnvironment from './core/SceneEnvironment';
import CentralGlobeCore from './core/CentralGlobeCore';
import StagePedestalNode from './core/StagePedestalNode';
import CurvedStream3D from './core/CurvedStream3D';
import CyberFloor from './core/CyberFloor';

const getStreamColor = (status) => {
  const s = (status || '').toUpperCase();
  if (s === 'COMPLETED') return '#00ff88'; // Green when completed
  if (s === 'CURRENT' || s === 'IN_PROGRESS') return '#ffb700'; // Yellow when current
  return '#00f0ff'; // Blue before starting
};

export default function WorkflowScene({ stages = [], project = null, onNodeClick }) {
  const [hoveredNodeId, setHoveredNodeId] = useState(null);

  const isStreamActive = (id) => hoveredNodeId === id;
  const isStreamDimmed = (id) => hoveredNodeId && hoveredNodeId !== id;

  const handleNodeClick = (nodeCode) => {
    if (onNodeClick) {
      onNodeClick(nodeCode);
      return;
    }

    // Default: smooth scroll to the target workflow step card
    const stepMap = {
      'brd': 'workflow-step-brd',
      'ssa': 'workflow-step-ssa',
      'sttm': 'workflow-step-sttm',
      'project readiness': 'workflow-step-readiness',
      'readiness': 'workflow-step-readiness'
    };

    const targetId = stepMap[nodeCode.toLowerCase()];
    if (targetId) {
      const element = document.getElementById(targetId);
      if (element) {
        element.scrollIntoView({ behavior: 'smooth', block: 'center' });
        element.style.transition = 'box-shadow 0.4s ease, border-color 0.4s ease';
        element.style.borderColor = 'var(--cyan-primary)';
        element.style.boxShadow = '0 0 20px rgba(0, 240, 255, 0.35)';
        setTimeout(() => {
          element.style.borderColor = '';
          element.style.boxShadow = '';
        }, 2000);
      }
    }
  };

  const status01 = stages[0]?.status || 'LOCKED';
  const status02 = stages[1]?.status || 'LOCKED';
  const status03 = stages[2]?.status || 'LOCKED';
  const status04 = stages[3]?.status || 'LOCKED';

  return (
    <div style={{ width: '100%', height: '100%', minHeight: '480px', position: 'relative' }}>
      <Canvas style={{ width: '100%', height: '100%' }}>
        <Suspense fallback={null}>
          <SceneEnvironment cameraPos={[0, 0.2, 13.2]} fov={42} useBounds={false}>
            {/* Minimal Cyber Floor */}
            <CyberFloor position={[0, -3.8, 0]} hoveredNodeId={hoveredNodeId} />

            {/* Central Holographic Globe */}
            <CentralGlobeCore
              position={[0, 0.6, 0]}
              projectName={project?.projectName || 'Active Project'}
              domain={project?.domain || 'Enterprise Data'}
              isHovered={hoveredNodeId === 'core'}
              onClick={() => setHoveredNodeId(hoveredNodeId === 'core' ? null : 'core')}
            />

            {/* -------------------------------------------------------------
                DATA CONDUITS (Connected directly to symbol centers)
                ------------------------------------------------------------- */}
            {/* 01 BRD -> Central Globe */}
            <CurvedStream3D
              start={[-8.2, 1.8, -0.2]}
              end={[-2.1, 0.7, -0.1]}
              color={getStreamColor(status01)}
              archHeight={0.5}
              speed={0.22}
              particleCount={3}
              isHighlighted={isStreamActive('brd')}
              dimmed={isStreamDimmed('brd')}
            />

            {/* 02 SSA -> Central Globe */}
            <CurvedStream3D
              start={[-7.8, -1.8, 0.4]}
              end={[-2.1, 0.2, 0.2]}
              color={getStreamColor(status02)}
              archHeight={0.4}
              speed={0.22}
              particleCount={3}
              isHighlighted={isStreamActive('ssa')}
              dimmed={isStreamDimmed('ssa')}
            />

            {/* -------------------------------------------------------------
                DATA CONDUITS (Central Core -> Outputs)
                ------------------------------------------------------------- */}
            {/* Central Globe -> 03 STTM */}
            <CurvedStream3D
              start={[2.1, 0.7, -0.1]}
              end={[8.2, 1.8, -0.2]}
              color={getStreamColor(status03)}
              archHeight={0.5}
              speed={0.22}
              particleCount={3}
              isHighlighted={isStreamActive('sttm')}
              dimmed={isStreamDimmed('sttm')}
            />

            {/* Central Globe -> 04 READINESS */}
            <CurvedStream3D
              start={[2.1, 0.2, 0.2]}
              end={[7.8, -1.8, 0.4]}
              color={getStreamColor(status04)}
              archHeight={0.4}
              speed={0.2}
              particleCount={3}
              isHighlighted={isStreamActive('readiness')}
              dimmed={isStreamDimmed('readiness')}
            />

            {/* -------------------------------------------------------------
                THE 4 STAGE NODES (Only short code, no numbers, no subtitles)
                ------------------------------------------------------------- */}
            {/* Node 01: BRD */}
            <StagePedestalNode
              code="BRD"
              iconType="document"
              position={[-8.2, 1.8, -0.2]}
              status={status01}
              isHighlighted={hoveredNodeId === 'brd'}
              dimmed={hoveredNodeId && hoveredNodeId !== 'brd'}
              onHover={setHoveredNodeId}
              onClick={handleNodeClick}
            />

            {/* Node 02: SSA */}
            <StagePedestalNode
              code="SSA"
              iconType="database"
              position={[-7.8, -1.8, 0.4]}
              status={status02}
              isHighlighted={hoveredNodeId === 'ssa'}
              dimmed={hoveredNodeId && hoveredNodeId !== 'ssa'}
              onHover={setHoveredNodeId}
              onClick={handleNodeClick}
            />

            {/* Node 03: STTM */}
            <StagePedestalNode
              code="STTM"
              iconType="network"
              position={[8.2, 1.8, -0.2]}
              status={status03}
              isHighlighted={hoveredNodeId === 'sttm'}
              dimmed={hoveredNodeId && hoveredNodeId !== 'sttm'}
              onHover={setHoveredNodeId}
              onClick={handleNodeClick}
            />

            {/* Node 04: READINESS */}
            <StagePedestalNode
              code="READINESS"
              iconType="shield"
              position={[7.8, -1.8, 0.4]}
              status={status04}
              isHighlighted={hoveredNodeId === 'readiness'}
              dimmed={hoveredNodeId && hoveredNodeId !== 'readiness'}
              onHover={setHoveredNodeId}
              onClick={handleNodeClick}
            />
          </SceneEnvironment>
        </Suspense>
      </Canvas>
    </div>
  );
}
