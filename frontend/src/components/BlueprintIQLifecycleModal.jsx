import React, { useEffect } from 'react';
import { 
  FileText, 
  Layers, 
  Table, 
  BrainCircuit, 
  Database, 
  Network, 
  ShieldCheck, 
  X, 
  CheckCircle2, 
  AlertTriangle, 
  XCircle 
} from 'lucide-react';
import './BlueprintIQLifecycleModal.css';

const NODE_CONFIGS = {
  brd: {
    id: 'brd',
    title: 'BRD',
    subtitle: 'Business Requirements Document',
    color: '#00f0ff',
    theme: 'cyan',
    icon: FileText,
    category: 'Input Artifact',
    sections: {
      s1Title: 'WHAT YOU PROVIDE',
      s1Text: 'Upload the Business Requirements Document (BRD).',
      s2Title: 'WHAT BLUEPRINTIQ DOES',
      s2Text: 'BlueprintIQ analyzes the complete BRD to understand the business context, objectives, scope, processes, requirements, business rules, data needs, ambiguities, conflicts, and gaps.',
      s3Title: 'WHAT YOU REVIEW / DECIDE',
      s3Text: 'BlueprintIQ presents findings and areas requiring clarification. You can provide clarification or correction in natural language, review the interpreted clarification, and approve, reject, or correct the decision. The original BRD remains unchanged.',
      s4Title: 'WHAT MOVES FORWARD',
      s4Text: 'Approved decisions become part of the Final Validated Business Context.'
    }
  },
  ssa: {
    id: 'ssa',
    title: 'SSA',
    subtitle: 'Source System Analysis',
    color: '#00f0ff',
    theme: 'cyan',
    icon: Layers,
    category: 'Input Artifact',
    sections: {
      s1Title: 'WHAT YOU PROVIDE',
      s1Text: '• Upload an existing SSA/source documentation\nOR\n• Provide controlled read-only access to the source database.',
      s2Title: 'WHAT BLUEPRINTIQ DOES',
      s2Text: 'BlueprintIQ analyzes source structures, tables, columns, data types, keys, relationships, source characteristics, granularity, data coverage, and source limitations. If actual source data is available, profiling evidence can also be used.',
      s3Title: 'WHAT YOU REVIEW / DECIDE',
      s3Text: 'Review source findings, feasibility issues, ambiguities, and limitations. Provide clarification or correction where required. BlueprintIQ must distinguish documented information from observed or profiled source evidence.',
      s4Title: 'WHAT MOVES FORWARD',
      s4Text: 'The Final Source Context and source evidence support Data Requirements and Data Model Review.'
    }
  },
  sttm: {
    id: 'sttm',
    title: 'STTM',
    subtitle: 'Source-to-Target Mapping',
    color: '#00f0ff',
    theme: 'cyan',
    icon: Table,
    category: 'Input Artifact',
    sections: {
      s1Title: 'WHAT YOU PROVIDE',
      s1Text: 'Upload the current Source-to-Target Mapping (STTM).',
      s2Title: 'WHAT BLUEPRINTIQ DOES',
      s2Text: 'BlueprintIQ understands and assesses source-to-target mappings, transformations, joins, filters, business rules, derived values, lookups, data types, historical logic, and mapping completeness against validated requirements, data requirements, source evidence, approved data model, and approved business rules.',
      s3Title: 'WHAT YOU REVIEW / DECIDE',
      s3Text: 'Review mapping findings and correct issues where required. If the STTM needs correction outside BlueprintIQ, upload the corrected STTM as a new version. The previous version must remain available for traceability.',
      s4Title: 'WHAT MOVES FORWARD',
      s4Text: 'The corrected/current STTM proceeds through STTM Validation and Requirement Satisfaction.'
    }
  },
  business: {
    id: 'business',
    title: 'BUSINESS',
    subtitle: 'Phase 1 — Business Analysis',
    color: '#00ff88',
    theme: 'emerald',
    icon: BrainCircuit,
    category: 'Intelligence Review',
    sections: {
      s1Title: 'PURPOSE',
      s1Text: 'Understand and validate what the business needs from the data warehouse.',
      s2Title: 'WHAT BLUEPRINTIQ DOES',
      s2Text: 'BlueprintIQ analyzes the validated BRD context and requirements to identify requirement gaps, ambiguities, conflicts, business rules, data needs, and requirement quality issues across the complete BRD rather than relying on specific document headings.',
      s3Title: 'WHAT YOU REVIEW / DECIDE',
      s3Text: 'You review findings and provide natural-language clarification, correction, approval, rejection, or decisions. Approved decisions become project truth.',
      s4Title: 'WHAT MOVES FORWARD',
      s4Text: 'The Final Validated Business Context becomes the authoritative business input for Data Model Review.'
    }
  },
  modeling: {
    id: 'modeling',
    title: 'MODELING',
    subtitle: 'Phase 2 — Data Model Review',
    color: '#00ff88',
    theme: 'emerald',
    icon: Database,
    category: 'Intelligence Review',
    sections: {
      s1Title: 'PURPOSE',
      s1Text: 'Determine how the validated business and data requirements should be represented in the data warehouse.',
      s2Title: 'WHAT BLUEPRINTIQ DOES',
      s2Text: 'BlueprintIQ uses Final Validated Business Context, Validated Requirements, Data Requirements, Final Source Context, and Source Data Profile to evaluate the dimensional model (facts, dimensions, grain, measures, attributes, keys, relationships, historical behavior, source feasibility, model completeness and consistency).',
      s3Title: 'WHAT YOU REVIEW / DECIDE',
      s3Text: 'Review model findings and approve or correct required modeling decisions. BlueprintIQ does not silently change the model.',
      s4Title: 'WHAT MOVES FORWARD',
      s4Text: 'The Final Validated Data Model becomes the foundation for STTM Assessment and Validation.'
    }
  },
  mapping: {
    id: 'mapping',
    title: 'MAPPING',
    subtitle: 'Phase 3 — Mapping Validation',
    color: '#00ff88',
    theme: 'emerald',
    icon: Network,
    category: 'Intelligence Review',
    sections: {
      s1Title: 'PURPOSE',
      s1Text: 'Validate that the STTM correctly implements the approved requirements and data model.',
      s2Title: 'WHAT BLUEPRINTIQ DOES',
      s2Text: 'BlueprintIQ validates source-to-target mappings, transformations, business rules, joins, filters, lookups, derived values, data types, historical logic, mapping completeness, and requirement traceability.',
      s3Title: 'WHAT YOU REVIEW / DECIDE',
      s3Text: 'Review validation findings. Resolve issues, approve decisions, or upload a corrected STTM as a new version for reassessment and revalidation.',
      s4Title: 'WHAT MOVES FORWARD',
      s4Text: 'The validated mapping solution proceeds to Requirement Satisfaction.'
    }
  },
  readiness: {
    id: 'readiness',
    title: 'READINESS',
    subtitle: 'Project Readiness',
    color: '#ffb700',
    theme: 'amber',
    icon: ShieldCheck,
    category: 'Final Outcome',
    isReadiness: true,
    sections: {
      s1Title: 'PURPOSE',
      s1Text: 'Determine whether the proposed data warehouse solution is ready to proceed into engineering development.',
      s2Title: 'WHAT BLUEPRINTIQ DOES',
      s2Text: 'BlueprintIQ consolidates the results from Business Analysis, Data Model Review, Mapping Validation, and Requirement Satisfaction to evaluate requirement coverage, source support, data model validity, STTM validity, traceability, open issues, decisions, exceptions, revalidation status, and source limitations.',
      s3Title: 'FINAL DECISION',
      readinessStates: [
        {
          label: 'READY',
          desc: 'The solution is sufficiently defined, supported, validated, and traceable.',
          icon: CheckCircle2,
          color: '#00ff88'
        },
        {
          label: 'CONDITIONALLY READY',
          desc: 'The solution can proceed with documented and approved limitations or exceptions.',
          icon: AlertTriangle,
          color: '#ffaa00'
        },
        {
          label: 'NOT READY',
          desc: 'Material issues, unsupported requirements, unresolved conflicts, or incomplete validation prevent readiness.',
          icon: XCircle,
          color: '#ff4655'
        }
      ],
      s4Title: 'WHAT HAPPENS NEXT',
      nextAction: [
        { state: 'If READY', action: 'Proceed into engineering development.' },
        { state: 'If CONDITIONALLY READY', action: 'Proceed with approved conditions and tracked follow-up items.' },
        { state: 'If NOT READY', action: 'Resolve outstanding issues and return to the affected phase for revalidation.' }
      ]
    }
  }
};

export default function BlueprintIQLifecycleModal({ nodeId, onClose }) {
  const config = nodeId ? NODE_CONFIGS[nodeId] : null;

  // ESC key listener to close popup
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  if (!config) return null;

  const IconComp = config.icon;
  const sec = config.sections;

  return (
    <div className="lifecycle-modal-backdrop" onClick={onClose}>
      <div 
        className={`lifecycle-modal-container theme-${config.theme}`}
        onClick={(e) => e.stopPropagation()}
        style={{ '--accent-color': config.color }}
      >
        {/* Modal Header */}
        <div className="modal-header">
          <div className="modal-header-left">
            <div className="modal-icon-badge">
              <IconComp size={20} />
            </div>
            <div>
              <div className="modal-category-tag">{config.category}</div>
              <h2 className="modal-title">{config.title}</h2>
              <div className="modal-subtitle">{config.subtitle}</div>
            </div>
          </div>

          <button 
            className="modal-close-btn" 
            onClick={onClose}
            title="Close (ESC)"
            aria-label="Close explanation"
          >
            <X size={18} />
          </button>
        </div>

        {/* Modal Body - 4 Workflow Sections */}
        <div className="modal-body-scroll">
          <div className="workflow-sections-grid">
            
            {/* Section 1 */}
            <div className="workflow-section-card">
              <div className="section-card-num">01</div>
              <div className="section-card-title">{sec.s1Title}</div>
              <p className="section-card-text">{sec.s1Text}</p>
            </div>

            {/* Section 2 */}
            <div className="workflow-section-card">
              <div className="section-card-num">02</div>
              <div className="section-card-title">{sec.s2Title}</div>
              <p className="section-card-text">{sec.s2Text}</p>
            </div>

            {/* Section 3 */}
            <div className="workflow-section-card">
              <div className="section-card-num">03</div>
              <div className="section-card-title">{sec.s3Title}</div>
              {config.isReadiness ? (
                <div className="readiness-states-list">
                  {sec.readinessStates.map((st, idx) => (
                    <div key={idx} className="readiness-state-item" style={{ borderLeftColor: st.color }}>
                      <div className="state-item-header" style={{ color: st.color }}>
                        <st.icon size={14} />
                        <span>{st.label}</span>
                      </div>
                      <p className="state-item-desc">{st.desc}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="section-card-text">{sec.s3Text}</p>
              )}
            </div>

            {/* Section 4 */}
            <div className="workflow-section-card">
              <div className="section-card-num">04</div>
              <div className="section-card-title">{sec.s4Title}</div>
              {config.isReadiness ? (
                <div className="next-actions-list">
                  {sec.nextAction.map((act, idx) => (
                    <div key={idx} className="next-action-row">
                      <span className="action-state-tag">{act.state}:</span>
                      <span className="action-text">{act.action}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="section-card-text">{sec.s4Text}</p>
              )}
            </div>

          </div>
        </div>

        {/* Modal Footer */}
        <div className="modal-footer">
          <div className="modal-principle-quote">
            AI recommends, users decide, and BlueprintIQ validates.
          </div>
          <button className="modal-btn-close" onClick={onClose}>
            Close
          </button>
        </div>

      </div>
    </div>
  );
}
