import React, { Suspense, useMemo } from 'react';
import { Canvas } from '@react-three/fiber';
import SceneEnvironment from './core/SceneEnvironment';
import CyberFloor from './core/CyberFloor';
import BRDDocument3D from './processing/BRDDocument3D';
import DocumentParticleStream from './processing/DocumentParticleStream';
import ProcessingCore3D from './processing/ProcessingCore3D';
import IntelligenceNode3D from './processing/IntelligenceNode3D';
import ProcessingConduits from './processing/ProcessingConduits';

export const BRD_ANALYSIS_STAGES = [
  "INGESTING BRD...",
  "UNDERSTANDING BUSINESS CONTEXT...",
  "IDENTIFYING REQUIREMENTS...",
  "ANALYZING BUSINESS RULES...",
  "EXTRACTING DATA REQUIREMENTS...",
  "CHECKING REQUIREMENT CONSISTENCY...",
  "IDENTIFYING GAPS AND AMBIGUITIES...",
  "BUILDING VALIDATED BUSINESS CONTEXT...",
  "FINALIZING ANALYSIS...",
  "ANALYSIS COMPLETE"
];

export const STAGE_TELEMETRY = [
  "[BRD_INGEST] Ingesting complete document artifact for full-context assessment...",
  "[BIZ_CONTEXT] Evaluating business problem, objectives, processes & scope...",
  "[REQ_IDENT] Identifying requirements, functional expectations & use cases...",
  "[BIZ_RULES] Analyzing business rules, operational logic & conditions...",
  "[DATA_NEEDS] Extracting core business entities, data requirements & attributes...",
  "[CONSISTENCY] Checking requirement consistency, scope alignment & relationships...",
  "[GAP_DETECT] Classifying evidence for ambiguity, contradictions & missing data...",
  "[CTX_SYNTHESIS] Constructing Final Validated Business Context...",
  "[FINAL_REVIEW] Verifying assessment criteria, traceability & downstream readiness...",
  "[COMPLETED] Business Analysis assessment completed with full traceability."
];

export default function BRDProcessingScene({
  fileName = 'Business_Requirements_Document.docx',
  fileSize = null,
  stageIndex = 0,
  isComplete = false
}) {
  // Compute individual node statuses based on the current stage
  const nodes = useMemo(() => {
    const getNodeStatus = (activeAt, resolvedAt) => {
      if (isComplete || stageIndex >= resolvedAt) return 'resolved';
      if (stageIndex === activeAt) return 'active';
      return 'pending';
    };

    return [
      {
        id: 'requirements',
        title: 'REQUIREMENTS',
        subtitle: 'Functional Specs',
        metric: '14 Extracted',
        position: [4.6, 2.2, 0],
        status: getNodeStatus(2, 3)
      },
      {
        id: 'rules',
        title: 'BUSINESS RULES',
        subtitle: 'Logic & Constraints',
        metric: '12 Rules Defined',
        position: [6.6, 0.8, 0.2],
        status: getNodeStatus(3, 4)
      },
      {
        id: 'entities',
        title: 'ENTITIES',
        subtitle: 'Domain Objects',
        metric: '8 Entities',
        position: [6.6, -0.8, 0.2],
        status: getNodeStatus(4, 5)
      },
      {
        id: 'dataNeeds',
        title: 'DATA NEEDS',
        subtitle: 'Source Inputs',
        metric: '6 Data Feeds',
        position: [4.6, -2.2, 0],
        status: getNodeStatus(4, 5)
      },
      {
        id: 'gaps',
        title: 'GAPS',
        subtitle: 'Missing Logic',
        metric: '3 Identified',
        position: [2.6, 3.0, -0.3],
        status: getNodeStatus(6, 7)
      },
      {
        id: 'ambiguities',
        title: 'AMBIGUITIES',
        subtitle: 'Vague Definitions',
        metric: '2 Flagged',
        position: [2.6, -3.0, -0.3],
        status: getNodeStatus(6, 7)
      }
    ];
  }, [stageIndex, isComplete]);

  return (
    <div style={{ width: '100%', height: '100%', minHeight: '520px', position: 'relative' }}>
      <Canvas style={{ width: '100%', height: '100%' }}>
        <Suspense fallback={null}>
          <SceneEnvironment cameraPos={[0, 0.2, 12.8]} fov={44} useBounds={false}>
            {/* Cyber Floor Grid */}
            <CyberFloor position={[0, -4.0, 0]} />

            {/* Floating Source Document (Left) */}
            <BRDDocument3D
              position={[-5.8, 0.2, 0]}
              fileName={fileName}
              fileSize={fileSize}
              isActive={!isComplete}
            />

            {/* Continuous Deconstruction Particle Stream (Doc -> Core) */}
            <DocumentParticleStream
              start={[-4.6, 0.2, 0]}
              end={[0, 0.2, 0]}
              active={stageIndex < 8}
              particleCount={32}
              speed={0.4}
            />

            {/* Central Intelligence Core */}
            <ProcessingCore3D
              position={[0, 0.2, 0]}
              currentStageIndex={stageIndex}
              stageTitle={BRD_ANALYSIS_STAGES[stageIndex] || 'Processing...'}
              isComplete={isComplete}
            />

            {/* Dynamic Conduits (Core -> 6 Intelligence Nodes) */}
            <ProcessingConduits
              nodes={nodes}
              corePos={[0, 0.2, 0]}
            />

            {/* 6 Structured Intelligence Nodes (Right Arc) */}
            {nodes.map((n) => (
              <IntelligenceNode3D
                key={n.id}
                position={n.position}
                title={n.title}
                subtitle={n.subtitle}
                metric={n.metric}
                status={n.status}
              />
            ))}
          </SceneEnvironment>
        </Suspense>
      </Canvas>
    </div>
  );
}
