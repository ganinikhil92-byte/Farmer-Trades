import React from 'react';
import { Link } from 'react-router-dom';
import { X, Sprout, Store, TrendingUp, BookOpen, HelpCircle, User, Plus } from 'lucide-react';

interface MobileMenuProps {
  open: boolean;
  onClose: () => void;
}

const MobileMenu: React.FC<MobileMenuProps> = ({ open, onClose }) => {
  if (!open) return null;

  return (
    <div className="ft-mobile-menu-overlay" role="dialog" aria-modal="true" aria-label="Navigation Menu">
      <div className="ft-mobile-menu-header">
        <div className="flex items-center gap-2.5">
          <div className="ft-nav-logo-badge">
            <Sprout className="w-5 h-5 text-[#245B35]" strokeWidth={2.4} />
          </div>
          <span className="font-serif font-bold text-[#14263D] tracking-tight text-lg">Farmer Trades</span>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="p-2 text-gray-600 hover:text-[#14263D] transition-colors"
          aria-label="Close navigation menu"
        >
          <X className="w-6 h-6" />
        </button>
      </div>

      <nav className="ft-mobile-menu-links">
        <Link to="/" className="ft-mobile-nav-item" onClick={onClose}>
          <Sprout className="w-5 h-5 text-[#245B35]" />
          <span>Home</span>
        </Link>
        <a href="#features" className="ft-mobile-nav-item" onClick={onClose}>
          <TrendingUp className="w-5 h-5 text-[#245B35]" />
          <span>Features</span>
        </a>
        <Link to="/buy" className="ft-mobile-nav-item" onClick={onClose}>
          <Store className="w-5 h-5 text-[#245B35]" />
          <span>Marketplace</span>
        </Link>
        <a href="#about" className="ft-mobile-nav-item" onClick={onClose}>
          <BookOpen className="w-5 h-5 text-[#245B35]" />
          <span>About</span>
        </a>
        <a href="#faq" className="ft-mobile-nav-item" onClick={onClose}>
          <HelpCircle className="w-5 h-5 text-[#245B35]" />
          <span>FAQ</span>
        </a>
      </nav>

      <div className="ft-mobile-menu-footer flex flex-col gap-2.5">
        <Link
          to="/login"
          className="ft-nav-btn-login w-full text-center py-2.5 flex items-center justify-center gap-2 text-sm"
          onClick={onClose}
        >
          <User className="w-4 h-4 text-white" />
          <span>Login</span>
        </Link>
        <Link
          to="/signup"
          className="ft-nav-btn-register w-full text-center py-2.5 flex items-center justify-center gap-2 text-sm"
          onClick={onClose}
        >
          <Plus className="w-4 h-4 text-white" strokeWidth={2.8} />
          <span>Register</span>
        </Link>
      </div>
    </div>
  );
};

export default MobileMenu;
