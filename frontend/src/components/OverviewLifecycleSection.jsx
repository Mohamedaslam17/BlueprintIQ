import React from 'react';
import { 
  FileText, 
  Layers, 
  Table, 
  BrainCircuit, 
  Database, 
  Network, 
  ShieldCheck,
  ChevronRight
} from 'lucide-react';
import './OverviewLifecycleSection.css';

export default function OverviewLifecycleSection() {
  return (
    <div className="lifecycle-pipeline-container">
      
      {/* -----------------------------------------------------------------
          COLUMN 1: WHAT ENTERS BLUEPRINTIQ (PROJECT ARTIFACTS)
          ----------------------------------------------------------------- */}
      <div className="pipeline-column artifacts-column">
        <div className="column-header">
          <div className="step-badge cyan-badge">01</div>
          <div className="column-subheading">WHAT ENTERS BLUEPRINTIQ</div>
          <h3 className="column-title">PROJECT ARTIFACTS</h3>
          <p className="column-desc">
            Core project inputs that provide the business requirements, source information, and mapping context required for assessment and validation.
          </p>
        </div>

        {/* Clean Stage Buttons */}
        <div className="pipeline-buttons-group">
          <div className="simple-stage-btn cyan-btn">
            <FileText size={18} className="btn-icon" />
            <span className="btn-code">BRD</span>
          </div>

          <div className="simple-stage-btn cyan-btn">
            <Layers size={18} className="btn-icon" />
            <span className="btn-code">SSA</span>
          </div>

          <div className="simple-stage-btn cyan-btn">
            <Table size={18} className="btn-icon" />
            <span className="btn-code">STTM</span>
          </div>
        </div>
      </div>

      {/* Pipeline Flow Conduit 1 */}
      <div className="pipeline-conduit">
        <div className="conduit-line cyan-emerald-gradient" />
        <div className="conduit-arrow-badge">
          <ChevronRight size={18} />
        </div>
      </div>

      {/* -----------------------------------------------------------------
          COLUMN 2: WHAT BLUEPRINTIQ DOES (INTELLIGENCE REVIEWS)
          ----------------------------------------------------------------- */}
      <div className="pipeline-column reviews-column">
        <div className="column-header">
          <div className="step-badge emerald-badge">02</div>
          <div className="column-subheading">WHAT BLUEPRINTIQ DOES</div>
          <h3 className="column-title">INTELLIGENCE REVIEWS</h3>
          <p className="column-desc">
            BlueprintIQ continuously assesses and validates the solution against business requirements, source evidence, data models, and mappings.
          </p>
        </div>

        {/* Clean Stage Buttons */}
        <div className="pipeline-buttons-group">
          <div className="simple-stage-btn emerald-btn">
            <BrainCircuit size={18} className="btn-icon" />
            <span className="btn-code">BUSINESS</span>
          </div>

          <div className="simple-stage-btn emerald-btn">
            <Database size={18} className="btn-icon" />
            <span className="btn-code">MODELING</span>
          </div>

          <div className="simple-stage-btn emerald-btn">
            <Network size={18} className="btn-icon" />
            <span className="btn-code">MAPPING</span>
          </div>
        </div>
      </div>

      {/* Pipeline Flow Conduit 2 */}
      <div className="pipeline-conduit">
        <div className="conduit-line emerald-amber-gradient" />
        <div className="conduit-arrow-badge">
          <ChevronRight size={18} />
        </div>
      </div>

      {/* -----------------------------------------------------------------
          COLUMN 3: WHAT BLUEPRINTIQ PRODUCES (FINAL OUTCOME)
          ----------------------------------------------------------------- */}
      <div className="pipeline-column outcome-column">
        <div className="column-header">
          <div className="step-badge amber-badge">03</div>
          <div className="column-subheading">WHAT BLUEPRINTIQ PRODUCES</div>
          <h3 className="column-title">FINAL OUTCOME</h3>
          <p className="column-desc">
            Consolidated assessment of whether the proposed data warehouse solution is sufficiently defined, supported, validated, and traceable to proceed into engineering development.
          </p>
        </div>

        {/* Clean Stage Buttons & Status Pills */}
        <div className="pipeline-buttons-group">
          <div className="simple-stage-btn amber-btn">
            <ShieldCheck size={18} className="btn-icon" />
            <span className="btn-code">PROJECT READINESS</span>
          </div>

          {/* Status Rating States */}
          <div className="readiness-states-row">
            <div className="readiness-state-pill ready-pill">
              <div className="state-dot ready-dot" />
              <span>READY</span>
            </div>

            <div className="readiness-state-pill conditional-pill">
              <div className="state-dot conditional-dot" />
              <span>CONDITIONALLY READY</span>
            </div>

            <div className="readiness-state-pill not-ready-pill">
              <div className="state-dot not-ready-dot" />
              <span>NOT READY</span>
            </div>
          </div>
        </div>
      </div>

    </div>
  );
}
