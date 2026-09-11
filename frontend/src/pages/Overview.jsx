import React, { useRef, useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import HeroScene from '../three/HeroScene';
import OverviewLifecycleSection from '../components/OverviewLifecycleSection';
import { ChevronDown, ChevronUp, ArrowRight } from 'lucide-react';
import './Overview.css';

export default function Overview() {
  const navigate = useNavigate();
  const pageContainerRef = useRef(null);
  const contentRef = useRef(null);
  const [showScrollTop, setShowScrollTop] = useState(false);

  // Scroll listener for back-to-top button
  useEffect(() => {
    const container = pageContainerRef.current;
    if (!container) return;

    const handleScroll = () => {
      setShowScrollTop(container.scrollTop > 350);
    };

    container.addEventListener('scroll', handleScroll);
    return () => container.removeEventListener('scroll', handleScroll);
  }, []);

  const scrollToContent = () => {
    contentRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const scrollToTop = () => {
    pageContainerRef.current?.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div className="overview-page-wrapper" ref={pageContainerRef}>
      
      {/* --------------------------------------------------------------------
          SECTION 1: FIRST VIEWPORT (FULLSCREEN 3D BLUEPRINTIQ HERO)
          -------------------------------------------------------------------- */}
      <section className="overview-hero-section">
        <div className="hero-canvas-container">
          <HeroScene />
        </div>

        {/* Bottom Scroll Cue Indicator */}
        <div 
          className="hero-scroll-cue" 
          onClick={scrollToContent} 
          title="Scroll down to explore architecture"
        >
          <div className="scroll-pill-inner">
            <div className="scroll-mouse-icon">
              <div className="mouse-wheel-dot" />
            </div>
            <span className="scroll-cue-text">SCROLL TO EXPLORE</span>
            <ChevronDown size={15} className="scroll-chevron-anim" />
          </div>
        </div>
      </section>

      {/* --------------------------------------------------------------------
          SECTION 2: SYSTEM ARCHITECTURE & LIFECYCLE
          -------------------------------------------------------------------- */}
      <section className="overview-explanation-section" ref={contentRef}>
        <div className="section-header-wrap">
          <span className="section-eyebrow">SYSTEM ARCHITECTURE & LIFECYCLE</span>
          <h2 className="section-title">The BlueprintIQ Validation Pipeline</h2>
          <p className="section-desc">
            BlueprintIQ automates pre-development evidence assessment across requirements, source systems, data models, and mappings before writing ETL code.
          </p>
        </div>

        {/* Three-Part Interactive Pipeline Overview with Hover Boxes */}
        <OverviewLifecycleSection />
      </section>

      {/* --------------------------------------------------------------------
          SECTION 3: CORE OPERATING PRINCIPLE & PROJECT ACTION
          -------------------------------------------------------------------- */}
      <section className="overview-principles-section">
        <div className="principle-banner-box">
          <div className="principle-eyebrow">CORE OPERATING PRINCIPLE</div>
          <h3 className="principle-quote">
            &ldquo;AI recommends, users decide, and BlueprintIQ validates.&rdquo;
          </h3>
          <div className="principle-accent-line" />

          {/* Direct Call to Action Button */}
          <div className="cta-action-wrap">
            <p className="cta-prompt-question">
              Ready to start building and validating your project?
            </p>
            <button 
              className="btn-start-building"
              onClick={() => navigate('/projects')}
              title="Go to Projects"
            >
              <span>Start Building Project</span>
              <ArrowRight size={18} />
            </button>
          </div>
        </div>
      </section>

      {/* --------------------------------------------------------------------
          FLOATING SCROLL-UP BUTTON
          -------------------------------------------------------------------- */}
      <button 
        className={`btn-scroll-to-top ${showScrollTop ? 'visible' : ''}`}
        onClick={scrollToTop}
        title="Scroll to Top"
        aria-label="Scroll to top"
      >
        <ChevronUp size={20} className="scroll-up-icon" />
      </button>

    </div>
  );
}
