import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import '../../styles/landing.css';
import LandingNavbar from './LandingNavbar';
import MobileMenu from './MobileMenu';
import HeroActions from './HeroActions';
import {
  TrendingUp,
  Store,
  MapPin,
  ArrowRight,
  Sprout,
  BarChart3,
  FlaskConical,
  CloudSun,
  ShieldCheck,
  ChevronDown,
  Users
} from 'lucide-react';

/* ── Floating Leaf Vector Graphic ── */
const FloatingLeaf: React.FC<{ className?: string; style?: React.CSSProperties }> = ({ className = '', style = {} }) => (
  <svg
    viewBox="0 0 44 44"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={`ft-leaf-svg ${className}`}
    style={style}
  >
    <path
      d="M10 34C13 22 21 11 38 7C37 24 28 33 10 34Z"
      fill="#3A6D2B"
    />
    <path
      d="M14 30C21 21 29 13 38 7"
      stroke="#8BC34A"
      strokeWidth="1.8"
      strokeLinecap="round"
    />
    <path
      d="M23 20C26 18 29 17 32 17"
      stroke="#8BC34A"
      strokeWidth="1.2"
      strokeLinecap="round"
    />
    <path
      d="M18 25C20 25 23 26 25 27"
      stroke="#8BC34A"
      strokeWidth="1.2"
      strokeLinecap="round"
    />
  </svg>
);

/* ── Illustrated Vintage Farm Tractor ── */
const LandscapeTractor: React.FC<{ className?: string }> = ({ className = '' }) => (
  <svg
    viewBox="0 0 110 75"
    fill="none"
    xmlns="http://www.w3.org/2000/svg"
    className={className}
    aria-hidden="true"
  >
    {/* Tractor Engine & Body */}
    <path
      d="M48 40H74C76 40 78 42 78 45V55H48V40Z"
      fill="#245B35"
    />
    <path
      d="M66 32H70V40H66V32Z"
      fill="#174024"
    />
    <rect x="67" y="25" width="3" height="10" fill="#14263D" rx="1.5" />
    {/* Cabin / Steering */}
    <path d="M42 36H48V45H42V36Z" fill="#174024" />
    <circle cx="45" cy="32" r="3.5" stroke="#14263D" strokeWidth="1.5" />
    {/* Rear Big Wheel */}
    <circle cx="34" cy="52" r="17" fill="#14263D" stroke="#DCEAC7" strokeWidth="2.5" />
    <circle cx="34" cy="52" r="9" fill="#5B833D" />
    <circle cx="34" cy="52" r="3.5" fill="#FFFFFF" />
    <line x1="34" y1="36" x2="34" y2="43" stroke="#DCEAC7" strokeWidth="2" strokeLinecap="round" />
    <line x1="34" y1="61" x2="34" y2="68" stroke="#DCEAC7" strokeWidth="2" strokeLinecap="round" />
    <line x1="18" y1="52" x2="25" y2="52" stroke="#DCEAC7" strokeWidth="2" strokeLinecap="round" />
    <line x1="43" y1="52" x2="50" y2="52" stroke="#DCEAC7" strokeWidth="2" strokeLinecap="round" />
    {/* Front Small Wheel */}
    <circle cx="74" cy="57" r="11" fill="#14263D" stroke="#DCEAC7" strokeWidth="2" />
    <circle cx="74" cy="57" r="5.5" fill="#5B833D" />
    <circle cx="74" cy="57" r="2.5" fill="#FFFFFF" />
    {/* Front Grille */}
    <rect x="77" y="44" width="2" height="8" fill="#88AA60" rx="0.5" />
  </svg>
);

/* ── Live APMC Karnataka Quotes ── */
interface MandiQuote {
  commodity: string;
  variety: string;
  market: string;
  district: string;
  modalPrice: string;
  change: string;
  isUp: boolean;
  arrival: string;
}

const MANDI_QUOTES: MandiQuote[] = [
  {
    commodity: 'Tomato',
    variety: 'Hybrid Local',
    market: 'Kolar APMC',
    district: 'Kolar',
    modalPrice: '₹1,850',
    change: '+2.4%',
    isUp: true,
    arrival: '420 qtl',
  },
  {
    commodity: 'Onion',
    variety: 'Red Medium',
    market: 'Yeshwanthpur APMC',
    district: 'Bengaluru Urban',
    modalPrice: '₹2,400',
    change: '-1.1%',
    isUp: false,
    arrival: '680 qtl',
  },
  {
    commodity: 'Pomegranate',
    variety: 'Bhagwa Export',
    market: 'Vijayapura APMC',
    district: 'Vijayapura',
    modalPrice: '₹12,500',
    change: '+3.2%',
    isUp: true,
    arrival: '160 qtl',
  },
  {
    commodity: 'Ragi',
    variety: 'Finger Millet Local',
    market: 'Bandipalya APMC',
    district: 'Mysuru',
    modalPrice: '₹3,450',
    change: '+1.5%',
    isUp: true,
    arrival: '310 qtl',
  },
  {
    commodity: 'Green Chilli',
    variety: 'G4 Hot',
    market: 'Belagavi APMC',
    district: 'Belagavi',
    modalPrice: '₹3,200',
    change: '+4.1%',
    isUp: true,
    arrival: '185 qtl',
  },
];

/* ── Verified Farm Harvest Lots with Authentic Photos ── */
interface VerifiedFarmLot {
  id: string;
  cropName: string;
  variety: string;
  location: string;
  quantity: string;
  unitPrice: string;
  image: string;
  harvestTag: string;
  farmerName: string;
}

const VERIFIED_LOTS: VerifiedFarmLot[] = [
  {
    id: 'lot-wm-01',
    cropName: 'Watermelon',
    variety: 'Sugar Baby (Grade A)',
    location: 'Kushtagi, Koppal',
    quantity: '12.5 Tons',
    unitPrice: '₹14 / kg',
    image: '/produce/fruits/watermelon.jpg',
    harvestTag: 'Harvested 18h ago',
    farmerName: 'Basavaraj Patil',
  },
  {
    id: 'lot-pg-02',
    cropName: 'Pomegranate',
    variety: 'Bhagwa Ruby Red',
    location: 'Indi, Vijayapura',
    quantity: '4.8 Tons',
    unitPrice: '₹120 / kg',
    image: '/produce/fruits/pomegranate.jpg',
    harvestTag: 'Ready for Dispatch',
    farmerName: 'Mallikarjun Biradar',
  },
  {
    id: 'lot-tm-03',
    cropName: 'Tomato',
    variety: 'Arka Rakshak Hybrid',
    location: 'Srinivaspur, Kolar',
    quantity: '6.2 Tons',
    unitPrice: '₹28 / kg',
    image: '/produce/vegetables/tomato.jpg',
    harvestTag: 'Field Packed',
    farmerName: 'Venkatappa Reddy',
  },
  {
    id: 'lot-cr-04',
    cropName: 'Carrot',
    variety: 'Ooty Red Premium',
    location: 'Chikkaballapur',
    quantity: '3.4 Tons',
    unitPrice: '₹35 / kg',
    image: '/produce/vegetables/carrot.jpg',
    harvestTag: 'Washed & Graded',
    farmerName: 'K. Venkatesh',
  },
  {
    id: 'lot-bn-05',
    cropName: 'Banana',
    variety: 'Grand Naine Robusta',
    location: 'Nanjangud, Mysuru',
    quantity: '15 Tons',
    unitPrice: '₹18 / kg',
    image: '/produce/fruits/banana.jpg',
    harvestTag: 'Direct from Orchard',
    farmerName: 'Suresh Kumar',
  },
];

/* ── FAQ Items ── */
const FAQ_ITEMS = [
  {
    q: 'How does the Crop Prediction tool work?',
    a: 'Our Crop Prediction model analyzes historical climatic parameters, soil nutrients (Nitrogen, Phosphorus, Potassium), pH levels, and seasonal rainfall to recommend the highest yielding crops for your specific district.',
  },
  {
    q: 'Can farmers sell produce directly to buyers without middlemen?',
    a: 'Yes! Farmer Trades provides a direct trade gateway. Verified farmers list their harvests with authentic photos, set their price per kilogram, and buyers purchase directly with zero broker commissions.',
  },
  {
    q: 'How are the APMC mandi prices updated?',
    a: 'Market rates are synchronized daily from Karnataka APMC Agmarknet reporting yards, providing transparent minimum, maximum, and modal prices across major district centers.',
  },
  {
    q: 'What is the turnaround time for Soil Testing requests?',
    a: 'After booking a soil test through the platform, a registered district lab partner collects your soil sample or receives your courier. Certified laboratory analysis reports are uploaded to your dashboard within 48 to 72 hours.',
  },
];

const FarmerTradesHero: React.FC = () => {
  const [menuOpen, setMenuOpen] = useState(false);
  const [activeFaq, setActiveFaq] = useState<number | null>(0);

  return (
    <div className="ft-page-shell">
      {/* ── 1. Top Navigation Bar ── */}
      <LandingNavbar menuOpen={menuOpen} setMenuOpen={setMenuOpen} />
      <MobileMenu open={menuOpen} onClose={() => setMenuOpen(false)} />

      {/* ── 2. Hero Section ── */}
      <section className="ft-hero-section">
        {/* Floating Organic Leaves (Antigravity Subtle Drift) */}
        <motion.div
          animate={{
            y: [-12, 12, -12],
            rotate: [0, 16, 0],
            x: [-4, 4, -4],
          }}
          transition={{ duration: 7, repeat: Infinity, ease: 'easeInOut' }}
          className="ft-floating-leaf-item"
          style={{ top: '16%', left: '4%' }}
        >
          <FloatingLeaf className="w-8 h-8" />
        </motion.div>

        <motion.div
          animate={{
            y: [-15, 15, -15],
            rotate: [0, -22, 0],
            x: [6, -6, 6],
          }}
          transition={{ duration: 8.5, repeat: Infinity, ease: 'easeInOut', delay: 1 }}
          className="ft-floating-leaf-item"
          style={{ top: '10%', right: '35%' }}
        >
          <FloatingLeaf className="w-7 h-7" />
        </motion.div>

        <motion.div
          animate={{
            y: [12, -12, 12],
            rotate: [0, 20, 0],
            x: [-5, 5, -5],
          }}
          transition={{ duration: 6.5, repeat: Infinity, ease: 'easeInOut', delay: 0.5 }}
          className="ft-floating-leaf-item"
          style={{ bottom: '26%', right: '3%' }}
        >
          <FloatingLeaf className="w-9 h-9" />
        </motion.div>

        <div className="ft-container">
          <div className="ft-hero-grid">
            {/* ── Left Column: Value Proposition & CTAs ── */}
            <motion.div
              initial={{ opacity: 0, y: 22 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
              className="ft-hero-copy-block"
            >
              {/* Badge: SMART AGRITECH PLATFORM */}
              <div className="ft-badge-pill">
                <Sprout className="w-3.5 h-3.5 text-[#245B35]" strokeWidth={2.4} />
                <span>SMART AGRITECH PLATFORM</span>
              </div>

              {/* Exact Brand Headline Matching Reference */}
              <h1 className="ft-hero-headline font-serif">
                Farmer Trades
                <br />
                Smart Agricultural
                <br />
                <span className="ft-headline-highlight">Crop Prediction and</span>
                <br />
                Trading Platform.
              </h1>

              {/* Subhead Paragraph */}
              <p className="ft-hero-subhead">
                Empowering farmers with intelligent crop prediction, market insights, and direct connections to buyers.
              </p>

              {/* Buttons: Explore Marketplace & Discover Features */}
              <HeroActions />
            </motion.div>

            {/* ── Right Column: Organic Farmer Visual with Tablet ── */}
            <motion.div
              initial={{ opacity: 0, scale: 0.96 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.8, delay: 0.15, ease: [0.16, 1, 0.3, 1] }}
              className="ft-hero-visual-wrap"
            >
              <div className="ft-farmer-visual-container">
                {/* Surrounding Sage Green Contour Bands */}
                <div className="ft-contour-shape ft-contour-outer" />
                <div className="ft-contour-shape ft-contour-mid" />
                <div className="ft-contour-shape ft-contour-inner" />

                {/* Floating Achievement Card: "Better Decisions — Higher Yields" */}
                <motion.div
                  animate={{ y: [-4, 4, -4] }}
                  transition={{ duration: 4.5, repeat: Infinity, ease: 'easeInOut' }}
                  className="ft-floating-achievement-card"
                >
                  <div className="ft-achievement-icon-wrap">
                    <TrendingUp className="w-5 h-5 text-[#245B35]" strokeWidth={2.5} />
                  </div>
                  <div className="ft-achievement-text">
                    <div className="ft-achievement-title">Better Decisions</div>
                    <div className="ft-achievement-sub">Higher Yields</div>
                  </div>
                </motion.div>

                {/* Organic Curved Farmer Frame with Warm Cream Border */}
                <div className="ft-organic-frame">
                  <img
                    src="/farmer_tablet_hero.jpg"
                    onError={(e) => {
                      e.currentTarget.src = '/farmer_hero_bg.jpg';
                    }}
                    alt="Farmer using smart technology in agricultural field"
                    className="ft-farmer-image"
                  />
                </div>
              </div>
            </motion.div>
          </div>
        </div>

        {/* ── Background Landscape: Rolling Sage Hills & Lower-Left Tractor ── */}
        <div className="ft-hero-landscape-bg" aria-hidden="true">
          <svg
            viewBox="0 0 1440 220"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            className="ft-landscape-svg ft-landscape-distant"
            preserveAspectRatio="none"
          >
            <path
              d="M0 135C240 75 480 175 740 115C1020 55 1240 145 1440 95V220H0V135Z"
              fill="#A8C47D"
              fillOpacity="0.5"
            />
          </svg>
          <svg
            viewBox="0 0 1440 180"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            className="ft-landscape-svg ft-landscape-near"
            preserveAspectRatio="none"
          >
            <path
              d="M0 80C300 135 620 35 980 90C1220 125 1360 80 1440 60V180H0V80Z"
              fill="#94B968"
              fillOpacity="0.75"
            />
          </svg>
          {/* Tractor illustration parked on the lower-left hillside */}
          <div className="ft-landscape-tractor-wrap">
            <LandscapeTractor className="w-18 h-12" />
          </div>
        </div>
      </section>

      {/* ── 3. Platform Highlight Strip (Exact 4 Items from Screenshot) ── */}
      <div className="ft-highlight-strip-container">
        <div className="ft-container">
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.55 }}
            className="ft-highlight-strip"
          >
            {/* 1. Smart Predictions */}
            <div className="ft-highlight-item">
              <div className="ft-highlight-icon-box">
                <Sprout className="w-5 h-5 text-[#245B35]" strokeWidth={2.2} />
              </div>
              <div>
                <div className="ft-highlight-title">Smart Predictions</div>
                <div className="ft-highlight-desc">Crop, Yield &amp; More</div>
              </div>
            </div>

            <div className="ft-highlight-sep" />

            {/* 2. Live Market Prices */}
            <div className="ft-highlight-item">
              <div className="ft-highlight-icon-box">
                <Store className="w-5 h-5 text-[#245B35]" strokeWidth={2.2} />
              </div>
              <div>
                <div className="ft-highlight-title">Live Market Prices</div>
                <div className="ft-highlight-desc">APMC Insights</div>
              </div>
            </div>

            <div className="ft-highlight-sep" />

            {/* 3. Direct Trading */}
            <div className="ft-highlight-item">
              <div className="ft-highlight-icon-box">
                <Users className="w-5 h-5 text-[#245B35]" strokeWidth={2.2} />
              </div>
              <div>
                <div className="ft-highlight-title">Direct Trading</div>
                <div className="ft-highlight-desc">Farmer to Buyer</div>
              </div>
            </div>

            <div className="ft-highlight-sep" />

            {/* 4. Empowering Farmers */}
            <div className="ft-highlight-item">
              <div className="ft-highlight-icon-box">
                <ShieldCheck className="w-5 h-5 text-[#245B35]" strokeWidth={2.2} />
              </div>
              <div>
                <div className="ft-highlight-title">Empowering Farmers</div>
                <div className="ft-highlight-desc">A Prosperous Future</div>
              </div>
            </div>
          </motion.div>
        </div>
      </div>

      {/* ── 4. Feature Showcase (Exact 4 Cards from Screenshot) ── */}
      <section id="features" className="ft-feature-section">
        <div className="ft-container">
          <div className="ft-section-header-center">
            <div className="ft-section-badge">Powerful Features</div>
            <h2 className="ft-section-title-large font-serif">
              Everything You Need for Smart Agriculture
            </h2>
            <p className="ft-section-subtext">
              Advanced tools to help you farm better and trade smarter.
            </p>
          </div>

          <div className="ft-features-grid-4">
            {/* Card 1: Crop Prediction */}
            <motion.div whileHover={{ y: -6 }} className="ft-feature-card">
              <div className="ft-feature-icon-wrap ft-icon-green">
                <Sprout className="w-6 h-6 text-[#245B35]" />
              </div>
              <h3 className="ft-feature-title">Crop Prediction</h3>
              <p className="ft-feature-desc">Know what to grow with AI insights.</p>
              <div className="ft-feature-card-footer">
                <Link to="/farmer/predict-crop" className="ft-feature-arrow-btn" aria-label="Crop Prediction">
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </div>
            </motion.div>

            {/* Card 2: Yield Prediction */}
            <motion.div whileHover={{ y: -6 }} className="ft-feature-card">
              <div className="ft-feature-icon-wrap ft-icon-amber">
                <BarChart3 className="w-6 h-6 text-[#B45309]" />
              </div>
              <h3 className="ft-feature-title">Yield Prediction</h3>
              <p className="ft-feature-desc">Estimate your crop yield accurately.</p>
              <div className="ft-feature-card-footer">
                <Link to="/farmer/predict-yield" className="ft-feature-arrow-btn" aria-label="Yield Prediction">
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </div>
            </motion.div>

            {/* Card 3: Fertilizer Prediction */}
            <motion.div whileHover={{ y: -6 }} className="ft-feature-card">
              <div className="ft-feature-icon-wrap ft-icon-purple">
                <FlaskConical className="w-6 h-6 text-[#6D28D9]" />
              </div>
              <h3 className="ft-feature-title">Fertilizer Prediction</h3>
              <p className="ft-feature-desc">Get the right fertilizer recommendation.</p>
              <div className="ft-feature-card-footer">
                <Link to="/farmer/recommend-fertilizer" className="ft-feature-arrow-btn" aria-label="Fertilizer Prediction">
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </div>
            </motion.div>

            {/* Card 4: Weather Forecast */}
            <motion.div whileHover={{ y: -6 }} className="ft-feature-card">
              <div className="ft-feature-icon-wrap ft-icon-blue">
                <CloudSun className="w-6 h-6 text-[#0369A1]" />
              </div>
              <h3 className="ft-feature-title">Weather Forecast</h3>
              <p className="ft-feature-desc">Plan your farming with accurate weather.</p>
              <div className="ft-feature-card-footer">
                <Link to="/farmer/weather" className="ft-feature-arrow-btn" aria-label="Weather Forecast">
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* ── 5. Live Produce Marketplace Showcase ── */}
      <section className="ft-market-section">
        <div className="ft-container">
          <div className="ft-section-topbar">
            <div>
              <div className="ft-section-badge">Direct From Farm</div>
              <h2 className="ft-section-title-large font-serif">Fresh Harvest Ready for Trade</h2>
              <p className="ft-section-subtext">
                Certified quality produce listed directly by Karnataka farmers with verified weights.
              </p>
            </div>
            <Link to="/buy" className="ft-btn-hero-secondary shrink-0">
              <span>View All Produce</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
          </div>

          <div className="ft-produce-grid">
            {VERIFIED_LOTS.map((lot) => (
              <div key={lot.id} className="ft-produce-card">
                <div className="ft-produce-img-wrap">
                  <img
                    src={lot.image}
                    alt={`${lot.cropName} - ${lot.variety}`}
                    className="ft-produce-img"
                    loading="lazy"
                  />
                  <div className="ft-produce-tag">{lot.harvestTag}</div>
                </div>

                <div className="ft-produce-body">
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <span className="text-xs font-bold text-[#245B35] uppercase tracking-wider">
                      {lot.cropName}
                    </span>
                    <span className="ft-tabular text-sm font-bold text-[#14263D]">
                      {lot.unitPrice}
                    </span>
                  </div>

                  <h3 className="ft-produce-title">{lot.variety}</h3>

                  <div className="ft-produce-meta">
                    <div className="flex items-center gap-1.5 text-xs text-gray-500">
                      <MapPin className="w-3.5 h-3.5 text-gray-400 shrink-0" />
                      <span>{lot.location}</span>
                    </div>
                    <div className="flex items-center justify-between text-xs text-gray-600 pt-1.5 border-t border-gray-100">
                      <span className="text-gray-500">Available:</span>
                      <span className="ft-tabular font-semibold text-[#14263D]">{lot.quantity}</span>
                    </div>
                  </div>

                  <div className="ft-produce-footer">
                    <div className="text-[11px] text-gray-500 truncate">
                      By <span className="font-medium text-[#14263D]">{lot.farmerName}</span>
                    </div>
                    <Link to="/buy" className="ft-produce-btn">
                      <span>Buy Now</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </Link>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── 6. APMC Mandi Intelligence Board ── */}
      <section className="ft-apmc-section">
        <div className="ft-container">
          <div className="ft-section-header-center">
            <div className="ft-section-badge">State Mandi Integration</div>
            <h2 className="ft-section-title-large font-serif">
              Real-Time APMC Mandi Price Discovery
            </h2>
            <p className="ft-section-subtext">
              Track live market arrivals and modal quotes across Karnataka APMC market yards.
            </p>
          </div>

          <div className="ft-terminal-card max-w-4xl mx-auto">
            <div className="ft-terminal-header">
              <div className="flex items-center gap-2.5">
                <BarChart3 className="w-5 h-5 text-[#245B35]" />
                <span className="ft-terminal-title">Karnataka APMC Today's Modal Quotes</span>
              </div>
              <span className="ft-terminal-status">
                <span className="w-2 h-2 rounded-full bg-[#245B35] animate-pulse" />
                Live Rates
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="ft-terminal-table">
                <thead>
                  <tr>
                    <th className="text-left">Commodity / Variety</th>
                    <th className="text-left">Mandi Yard</th>
                    <th className="text-right">Arrival</th>
                    <th className="text-right">Modal Price</th>
                    <th className="text-right">Trend</th>
                  </tr>
                </thead>
                <tbody>
                  {MANDI_QUOTES.map((quote, idx) => (
                    <tr key={idx} className="ft-terminal-row">
                      <td>
                        <div className="font-semibold text-[#14263D]">{quote.commodity}</div>
                        <div className="text-xs text-gray-500">{quote.variety}</div>
                      </td>
                      <td>
                        <div className="text-sm text-gray-700">{quote.market}</div>
                        <div className="text-xs text-gray-500">{quote.district}</div>
                      </td>
                      <td className="text-right ft-tabular text-sm text-gray-600">
                        {quote.arrival}
                      </td>
                      <td className="text-right ft-tabular font-bold text-[#245B35] text-sm">
                        {quote.modalPrice} <span className="text-xs text-gray-500 font-normal">/ qtl</span>
                      </td>
                      <td className="text-right ft-tabular text-xs">
                        <span
                          className={`inline-flex items-center gap-0.5 px-2 py-0.5 rounded-full font-semibold ${
                            quote.isUp ? 'text-[#245B35] bg-[#E6F4E7]' : 'text-[#EF3425] bg-red-50'
                          }`}
                        >
                          {quote.change}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="ft-terminal-footer">
              <div className="text-xs text-gray-500">
                Data synced from Karnataka Agmarknet APMC Yards.
              </div>
              <Link to="/market-prices" className="text-xs font-semibold text-[#245B35] hover:underline inline-flex items-center gap-1">
                <span>View Full Karnataka Mandi Board</span>
                <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* ── 7. How Farmer Trades Works ── */}
      <section id="about" className="ft-workflow-section">
        <div className="ft-container">
          <div className="ft-section-header-center">
            <div className="ft-section-badge">Seamless Workflow</div>
            <h2 className="ft-section-title-large font-serif">How Farmer Trades Works</h2>
            <p className="ft-section-subtext">
              A transparent three-step gateway connecting cultivation to procurement.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="bg-[#FFFFFF] border border-[#E5EBE5] rounded-2xl p-8 text-center flex flex-col items-center shadow-xs">
              <div className="w-14 h-14 rounded-2xl bg-[#E6F4E7] text-[#245B35] flex items-center justify-center font-bold text-xl mb-5 font-serif">
                01
              </div>
              <h3 className="font-bold text-lg text-[#14263D] mb-2 font-serif">Predict &amp; Soil Test</h3>
              <p className="text-sm text-gray-600 leading-relaxed">
                Analyze soil data, get AI crop &amp; yield predictions, and book certified laboratory testing.
              </p>
            </div>

            <div className="bg-[#FFFFFF] border border-[#E5EBE5] rounded-2xl p-8 text-center flex flex-col items-center shadow-xs">
              <div className="w-14 h-14 rounded-2xl bg-[#E6F4E7] text-[#245B35] flex items-center justify-center font-bold text-xl mb-5 font-serif">
                02
              </div>
              <h3 className="font-bold text-lg text-[#14263D] mb-2 font-serif">List Authentic Harvest</h3>
              <p className="text-sm text-gray-600 leading-relaxed">
                Farmers list verified produce with photos and weight, tracking real APMC market prices.
              </p>
            </div>

            <div className="bg-[#FFFFFF] border border-[#E5EBE5] rounded-2xl p-8 text-center flex flex-col items-center shadow-xs">
              <div className="w-14 h-14 rounded-2xl bg-[#E6F4E7] text-[#245B35] flex items-center justify-center font-bold text-xl mb-5 font-serif">
                03
              </div>
              <h3 className="font-bold text-lg text-[#14263D] mb-2 font-serif">Trade Directly</h3>
              <p className="text-sm text-gray-600 leading-relaxed">
                Wholesale buyers and consumers purchase directly with instant UPI and bank settlement.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* ── 8. FAQ Accordion ── */}
      <section id="faq" className="ft-faq-section">
        <div className="ft-container">
          <div className="ft-section-header-center">
            <div className="ft-section-badge">Got Questions?</div>
            <h2 className="ft-section-title-large font-serif">Frequently Asked Questions</h2>
            <p className="ft-section-subtext">
              Everything you need to know about our AgriTech platform and trading services.
            </p>
          </div>

          <div className="ft-faq-container">
            {FAQ_ITEMS.map((item, idx) => (
              <div
                key={idx}
                className={`ft-faq-item ${activeFaq === idx ? 'active' : ''}`}
              >
                <button
                  type="button"
                  className="ft-faq-question"
                  onClick={() => setActiveFaq(activeFaq === idx ? null : idx)}
                >
                  <span className="font-serif font-semibold text-[#14263D]">{item.q}</span>
                  <ChevronDown
                    className={`w-5 h-5 text-gray-500 transition-transform ${
                      activeFaq === idx ? 'rotate-180 text-[#245B35]' : ''
                    }`}
                  />
                </button>
                <AnimatePresence>
                  {activeFaq === idx && (
                    <motion.div
                      initial={{ opacity: 0, height: 0 }}
                      animate={{ opacity: 1, height: 'auto' }}
                      exit={{ opacity: 0, height: 0 }}
                      transition={{ duration: 0.2 }}
                      className="ft-faq-answer text-gray-600"
                    >
                      {item.a}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── 9. Final Call to Action ── */}
      <section className="ft-cta-section">
        <div className="ft-container">
          <div className="ft-cta-card">
            <h2 className="ft-cta-title font-serif">
              Ready to Transform Your Farming Journey?
            </h2>
            <p className="ft-cta-sub">
              Join thousands of Karnataka farmers and commercial buyers getting higher yields and fair market prices.
            </p>
            <div className="flex flex-wrap justify-center gap-4">
              <Link to="/signup" className="ft-btn-cta-primary">
                <span>Get Started for Free</span>
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link to="/buy" className="ft-btn-cta-secondary">
                <span>Browse Marketplace</span>
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* ── 10. Premium Light Footer ── */}
      <footer className="ft-footer">
        <div className="ft-container">
          <div className="ft-footer-grid">
            <div className="ft-footer-brand">
              <div className="flex items-center gap-2 mb-3">
                <div className="ft-nav-logo-badge">
                  <Sprout className="w-5 h-5 text-[#245B35]" strokeWidth={2.4} />
                </div>
                <span className="text-xl font-bold text-[#14263D] tracking-tight font-serif">Farmer Trades</span>
              </div>
              <p className="text-sm text-gray-600 leading-relaxed max-w-sm mb-4">
                Smart Agricultural Crop Prediction and Trading Platform. Empowering Karnataka farmers with intelligent crop advisory and direct fair-price trading.
              </p>
            </div>

            <div>
              <h4 className="ft-footer-heading font-serif">Platform</h4>
              <ul className="ft-footer-links">
                <li><Link to="/buy">Produce Marketplace</Link></li>
                <li><Link to="/crops">Crop Directory</Link></li>
                <li><Link to="/market-prices">APMC Mandi Rates</Link></li>
                <li><Link to="/signup">Farmer Registration</Link></li>
              </ul>
            </div>

            <div>
              <h4 className="ft-footer-heading font-serif">Smart Tools</h4>
              <ul className="ft-footer-links">
                <li><Link to="/login">Crop Prediction AI</Link></li>
                <li><Link to="/login">Yield Forecasts</Link></li>
                <li><Link to="/login">Fertilizer Advisory</Link></li>
                <li><Link to="/login">Soil Testing Booking</Link></li>
              </ul>
            </div>

            <div>
              <h4 className="ft-footer-heading font-serif">Legal &amp; Help</h4>
              <ul className="ft-footer-links">
                <li><Link to="/terms">Terms of Trade</Link></li>
                <li><Link to="/privacy">Privacy Policy</Link></li>
                <li><Link to="/refund-policy">Refund Policy</Link></li>
                <li><Link to="/contact">Helpdesk &amp; Contact</Link></li>
              </ul>
            </div>
          </div>

          <div className="ft-footer-bottom">
            <div className="text-xs text-gray-500">
              &copy; {new Date().getFullYear()} Farmer Trades Inc. Smart Agricultural Crop Prediction and Trading Platform.
            </div>
            <div className="text-xs text-gray-500 flex items-center gap-2">
              <span>Karnataka APMC Agmarknet Integrated</span>
              <span className="w-2 h-2 rounded-full bg-[#245B35]" />
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default FarmerTradesHero;
