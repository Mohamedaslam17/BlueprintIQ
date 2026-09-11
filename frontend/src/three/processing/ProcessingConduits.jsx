import React from 'react';
import CurvedStream3D from '../core/CurvedStream3D';

export default function ProcessingConduits({ nodes = [], corePos = [0, 0.2, 0] }) {
  return (
    <group>
      {nodes.map((node) => {
        const isResolved = node.status === 'resolved';
        const isActive = node.status === 'active';
        
        let color = '#38bdf8';
        if (isResolved) color = '#00ff88';
        if (isActive) color = '#ffb700';

        return (
          <CurvedStream3D
            key={node.id}
            start={corePos}
            end={node.position}
            color={color}
            archHeight={node.position[1] > 0 ? 0.35 : -0.35}
            particleCount={isActive ? 5 : (isResolved ? 3 : 1)}
            speed={isActive ? 0.45 : (isResolved ? 0.2 : 0.08)}
            isHighlighted={isActive || isResolved}
            dimmed={!isActive && !isResolved}
          />
        );
      })}
    </group>
  );
}
