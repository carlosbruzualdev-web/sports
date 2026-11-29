import Link from "next/link";
import { Home, TrendingUp, BarChart3, Settings } from "lucide-react";

export default function Header() {
  return (
    <header className="bg-white border-b border-gray-200 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
        <div className="flex justify-between items-center">
          {/* Logo */}
          <Link href="/" className="flex items-center space-x-2">
            <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
              <TrendingUp className="w-5 h-5 text-white" />
            </div>
            <span className="text-xl font-bold text-gray-900">SBP</span>
          </Link>

          {/* Navigation */}
          <nav className="hidden md:flex space-x-8">
            <Link href="/" className="text-gray-600 hover:text-gray-900 font-medium text-sm">
              <Home className="w-4 h-4 inline mr-2" />
              Dashboard
            </Link>
            <Link href="/predictions" className="text-gray-600 hover:text-gray-900 font-medium text-sm">
              <TrendingUp className="w-4 h-4 inline mr-2" />
              Predictions
            </Link>
            <Link href="/backtest" className="text-gray-600 hover:text-gray-900 font-medium text-sm">
              <BarChart3 className="w-4 h-4 inline mr-2" />
              Backtest
            </Link>
            <Link href="/settings" className="text-gray-600 hover:text-gray-900 font-medium text-sm">
              <Settings className="w-4 h-4 inline mr-2" />
              Settings
            </Link>
          </nav>

          {/* User menu (placeholder) */}
          <div className="flex items-center space-x-4">
            <button className="btn-secondary text-sm">
              Connect Wallet
            </button>
          </div>
        </div>
      </div>
    </header>
  );
}
