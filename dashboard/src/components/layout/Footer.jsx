/**
 * Footer Component
 * Legal links and copyright footer for dashboard pages
 */

import { Link } from 'react-router-dom';

const Footer = () => {
  return (
    <footer className="bg-white border-t border-gray-200 mt-auto">
      <div className="max-w-7xl mx-auto px-4 py-6">
        {/* Legal Links */}
        <div className="flex flex-wrap justify-center gap-x-6 gap-y-2 text-sm text-gray-600 mb-4">
          <Link to="/terms" className="hover:text-gray-900 transition">
            Terms of Service
          </Link>
          <Link to="/privacy" className="hover:text-gray-900 transition">
            Privacy Policy
          </Link>
          <Link to="/cookie-policy" className="hover:text-gray-900 transition">
            Cookie Policy
          </Link>
          <Link to="/dpa" className="hover:text-gray-900 transition">
            Data Processing Agreement
          </Link>
          <Link to="/acceptable-use" className="hover:text-gray-900 transition">
            Acceptable Use Policy
          </Link>
        </div>

        {/* Copyright and Support */}
        <div className="flex flex-col sm:flex-row justify-between items-center text-xs text-gray-500 gap-2">
          <p>Wardian — open-source, MIT licensed.</p>
          <div className="flex gap-4">
            <a href="https://github.com/kc92/wardian" className="hover:text-gray-900 transition" target="_blank" rel="noopener noreferrer">
              GitHub
            </a>
            <a href="https://github.com/kc92/wardian/issues" className="hover:text-gray-900 transition" target="_blank" rel="noopener noreferrer">
              Report an Issue
            </a>
          </div>
        </div>
      </div>
    </footer>
  );
};

export default Footer;
