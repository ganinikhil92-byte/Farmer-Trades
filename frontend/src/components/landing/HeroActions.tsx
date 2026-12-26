import React from 'react';
import { Link } from 'react-router-dom';
import { Store, ArrowRight, Play } from 'lucide-react';

const HeroActions: React.FC = () => {
  return (
    <div className="ft-hero-cta-buttons">
      <Link
        to="/buy"
        className="ft-btn-hero-primary"
        title="Explore live agricultural marketplace"
      >
        <Store className="w-4 h-4 text-white" />
        <span>Explore Marketplace</span>
        <ArrowRight className="w-4 h-4 text-white ml-0.5" />
      </Link>

      <a
        href="#features"
        className="ft-btn-hero-secondary"
        title="Discover intelligent agriculture tools"
      >
        <Play className="w-3.5 h-3.5 fill-[#14263D] text-[#14263D]" />
        <span>Discover Features</span>
      </a>
    </div>
  );
};

export default HeroActions;
