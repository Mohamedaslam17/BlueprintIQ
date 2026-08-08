import React, { Suspense } from 'react';
import { Canvas } from '@react-three/fiber';
import SceneEnvironment from './core/SceneEnvironment';
import WorkflowNode from './core/WorkflowNode';
import ConnectionLine from './core/ConnectionLine';
import DataPulse from './core/DataPulse';

// Use a zig-zag vertical offset to prevent HTML labels from colliding horizontally
const POSITIONS = [
  [-12, 4, 0],  // BRD (High)
  [-4, -2, 0],  // SSA (Low)
  [4, 4, 0],    // STTM (High)
  [12, -2, 0]   // READINESS (Low)
];

export default function WorkflowScene({ stages }) {
  // stages expected to be an array of objects: { id, label, subtitle, status }
  
  return (
    <Canvas style={{ width: '100%', height: '100%' }}>
      <Suspense fallback={null}>
        {/* Fixed camera position, disabled Bounds to prevent aggressive auto-zoom */}
        <SceneEnvironment cameraPos={[0, 4, 25]} useBounds={false}>
          
          {/* Render Connections First so they are behind nodes if overlapping */}
          {stages.slice(0, 3).map((stage, i) => {
            const nextStage = stages[i + 1];
            // Connection is active if both nodes are completed, or source is completed and target is current/available
            const isCompleted = stage.status === 'COMPLETED' || stage.status === 'CURRENT';
            const color = isCompleted ? '#00f0ff' : '#ffaa00';
            
            return (
              <React.Fragment key={`conn-${i}`}>
                <ConnectionLine 
                  start={POSITIONS[i]} 
                  end={POSITIONS[i+1]} 
                  color={color}
                  dashed={!isCompleted}
                  isCompleted={isCompleted}
                />
                {isCompleted && (
                  <DataPulse start={POSITIONS[i]} end={POSITIONS[i+1]} color="#00f0ff" active={true} speed={0.4} />
                )}
              </React.Fragment>
            );
          })}

          {/* Render Nodes */}
          {stages.map((stage, i) => (
            <WorkflowNode 
              key={stage.id}
              position={POSITIONS[i]}
              status={stage.status}
              label={stage.label}
              subtitle={stage.subtitle}
              step={i + 1}
            />
          ))}

        </SceneEnvironment>
      </Suspense>
    </Canvas>
  );
}
