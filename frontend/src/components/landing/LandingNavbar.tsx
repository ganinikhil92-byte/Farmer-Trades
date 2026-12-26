import React, { useCallback } from 'react';
import { Link } from 'react-router-dom';
import { Sprout, Menu, X, User, Plus } from 'lucide-react';

interface LandingNavbarProps {
  menuOpen: boolean;
  setMenuOpen: React.Dispatch<React.SetStateAction<boolean>>;
}

const LandingNavbar: React.FC<LandingNavbarProps> = ({ menuOpen, setMenuOpen }) => {
  const toggleMenu = useCallback(() => {
    setMenuOpen((prev) => !prev);
  }, [setMenuOpen]);

  return (
    <header className="ft-landing-nav" role="banner">
      <div className="ft-nav-inner">
        {/* ── Brand Logo ── */}
        <Link to="/" className="ft-nav-brand" aria-label="Farmer Trades Home">
          <div className="ft-nav-logo-badge">
            <Sprout className="w-5 h-5 text-[#245B35]" strokeWidth={2.4} />
          </div>
          <span className="ft-nav-brand-title font-serif">Farmer Trades</span>
        </Link>

        {/* ── Desktop Navigation Links ── */}
        <nav className="hidden md:flex items-center gap-8" aria-label="Primary navigation">
          <a href="#" className="ft-nav-link ft-nav-link-active">
            Home
            <span className="ft-active-bar" />
          </a>
          <a href="#features" className="ft-nav-link">
            Features
          </a>
          <Link to="/buy" className="ft-nav-link">
            Marketplace
          </Link>
          <a href="#about" className="ft-nav-link">
            About
          </a>
          <a href="#faq" className="ft-nav-link">
            FAQ
          </a>
        </nav>

        {/* ── Desktop CTAs (Login & Register Pills) ── */}
        <div className="hidden md:flex items-center gap-2.5">
          <Link to="/login" className="ft-nav-btn-login" title="Sign into Farmer Trades">
            <User className="w-3.5 h-3.5 text-white" />
            <span>Login</span>
          </Link>
          <Link to="/signup" className="ft-nav-btn-register" title="Create a new farmer or buyer account">
            <Plus className="w-3.5 h-3.5 text-white" strokeWidth={2.8} />
            <span>Register</span>
          </Link>
        </div>

        {/* ── Mobile Hamburger Toggle ── */}
        <button
          type="button"
          className="md:hidden ft-nav-hamburger"
          onClick={toggleMenu}
          aria-label={menuOpen ? 'Close menu' : 'Open menu'}
          aria-expanded={menuOpen}
        >
          {menuOpen ? <X className="w-5 h-5 text-[#14263D]" /> : <Menu className="w-5 h-5 text-[#14263D]" />}
        </button>
      </div>
    </header>
  );
};

export default LandingNavbar;
