import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  LayoutDashboard, 
  Store, 
  ShoppingBag, 
  Boxes, 
  Receipt,
  TrendingUp, 
  LineChart,
  Users,
  Sparkles,
  FileBarChart2,
  Settings,
  X,
  LogOut,
  ExternalLink
} from 'lucide-react';
import toast from 'react-hot-toast';
import { useAuth } from '../context/useAuth';
import Logo from './Logo';

export default function Sidebar({ isOpen, onClose }) {
  const { user, logout } = useAuth();

  const handleLogout = () => {
    logout();
    toast.success('Signed out successfully');
  };

  const role = (user?.tokenRole || (user?.role?.toLowerCase().includes('merchant') || user?.role?.toLowerCase().includes('vendor') ? 'vendor' : (user?.role?.toLowerCase().includes('customer') ? 'customer' : 'admin')));

  let navItems = [];
  if (role === 'vendor') {
    navItems = [
      { name: 'My Dashboard', path: '/', icon: LayoutDashboard },
      { name: 'My Products', path: '/products', icon: ShoppingBag },
      { name: 'My Inventory', path: '/inventory', icon: Boxes },
      { name: 'My Sales', path: '/transactions', icon: Receipt },
      { name: 'My Analytics', path: '/forecasting', icon: TrendingUp },
      { name: 'My Profile', path: '/settings', icon: Settings },
    ];
  } else if (role === 'customer') {
    navItems = [
      { name: 'Shop', path: '/', icon: ShoppingBag },
      { name: 'My Orders', path: '/transactions', icon: Receipt },
      { name: 'My Profile', path: '/settings', icon: Settings },
    ];
  } else {
    // Admin
    navItems = [
      { name: 'Dashboard', path: '/', icon: LayoutDashboard },
      { name: 'Vendors', path: '/vendors', icon: Store },
      { name: 'Products', path: '/products', icon: ShoppingBag },
      { name: 'Inventory', path: '/inventory', icon: Boxes },
      { name: 'Transactions', path: '/transactions', icon: Receipt },
      { name: 'Customers', path: '/customer-analytics', icon: Users },
      { name: 'Analytics', path: '/analytics', icon: TrendingUp },
      { name: 'Reports', path: '/reports', icon: FileBarChart2 },
      { name: 'Settings', path: '/settings', icon: Settings },
    ];
  }

  return (
    <>
      {/* Mobile Backdrop Overlay */}
      {isOpen && (
        <div
          onClick={onClose}
          className="fixed inset-0 bg-[#0F2C33]/60 z-40 lg:hidden backdrop-blur-xs transition-opacity"
        />
      )}

      {/* Sidebar Container */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-50 w-64 bg-gradient-to-b from-[#0F2C33] via-[#14363E] to-[#183C45] text-white flex flex-col justify-between shadow-2xl transition-transform duration-300 ease-in-out lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Top Header / Branding */}
        <div>
          <div className="h-20 flex items-center justify-between px-6 border-b border-white/10">
            <Logo showText={true} variant="light" size={28} />
            <button
              onClick={onClose}
              className="lg:hidden p-1.5 rounded-lg text-white/70 hover:text-white hover:bg-white/10 transition-colors"
              aria-label="Close sidebar"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Navigation Links */}
          <nav className="p-4 space-y-1 mt-2">
            <div className="px-3 pb-2 text-[10px] uppercase font-bold tracking-wider text-[#52DEE5]/70 flex items-center justify-between">
              <span>{role === 'customer' ? 'Customer Portal' : (role === 'vendor' ? 'Vendor Portal' : 'Overview & Control')}</span>
              <span className="text-[9px] uppercase px-1.5 py-0.5 rounded bg-white/10 text-cyan-200">
                {role}
              </span>
            </div>

            {navItems.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  end={item.path === '/'}
                  onClick={() => onClose && onClose()}
                  className={({ isActive }) =>
                    `flex items-center gap-3.5 px-3.5 py-2.5 rounded-xl text-sm transition-all duration-200 group ${
                      isActive
                        ? 'bg-white/20 text-white font-semibold shadow-xs backdrop-blur-xs'
                        : 'text-white/80 hover:bg-white/10 hover:text-white'
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <Icon
                        className={`w-4 h-4 shrink-0 transition-transform duration-200 group-hover:scale-110 ${
                          isActive ? 'text-[#52DEE5]' : 'text-[#52DEE5]/80 group-hover:text-white'
                        }`}
                      />
                      <span className="tracking-wide text-xs">{item.name}</span>
                      {isActive && (
                        <span className="ml-auto w-1.5 h-1.5 rounded-full bg-[#52DEE5] shadow-[0_0_15px_rgba(82,222,229,0.30)]" />
                      )}
                    </>
                  )}
                </NavLink>
              );
            })}

            {/* Analytics Prototypes */}
            <div className="pt-3 mt-3 border-t border-white/10 px-3 pb-1">
              <span className="text-[10px] uppercase font-bold tracking-wider text-[#52DEE5]/90 flex items-center justify-between">
                <span>Analytics Prototypes</span>
                <span className="text-[9px] px-1 rounded bg-[#52DEE5]/20 text-[#52DEE5]">BI</span>
              </span>
            </div>

            <a
              href="http://localhost:8501"
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-semibold text-cyan-200 bg-gradient-to-r from-cyan-500/20 via-teal-500/15 to-transparent hover:from-cyan-500/30 hover:to-teal-500/25 border border-cyan-400/40 shadow-xs transition-all group"
            >
              <Sparkles className="w-4 h-4 text-cyan-300 group-hover:scale-110 transition-transform shrink-0" />
              <span className="tracking-wide text-white">Streamlit BI Prototype</span>
              <span className="ml-auto text-[9px] uppercase px-1.5 py-0.5 rounded bg-cyan-400 text-[#0F2C33] font-black">
                8501 ↗
              </span>
            </a>

            <a
              href="http://127.0.0.1:8000/docs"
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-3 px-3.5 py-2 rounded-xl text-xs font-medium text-white/70 hover:text-white hover:bg-white/10 transition-all group"
            >
              <ExternalLink className="w-3.5 h-3.5 text-[#52DEE5] shrink-0" />
              <span className="tracking-wide">Swagger API Docs</span>
              <span className="ml-auto text-[9px] text-white/50">8000 ↗</span>
            </a>
          </nav>
        </div>

        {/* Bottom Section with Faint Wave Lines and Tagline */}
        <div className="relative overflow-hidden p-4 m-3 space-y-3">
          {/* User Profile Pill */}
          <div className="relative z-10 p-3 rounded-2xl bg-white/10 border border-white/15 backdrop-blur-xs flex items-center justify-between gap-2 shadow-sm">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-[#52DEE5] to-[#2BB8BF] text-white font-bold text-xs flex items-center justify-center shrink-0 ring-1 ring-white/30 shadow-xs">
                {user?.avatar || 'SA'}
              </div>
              <div className="min-w-0">
                <div className="text-xs font-semibold text-white truncate">
                  {user?.name || 'Siri Admin'}
                </div>
                <div className="text-[10px] text-[#52DEE5]/80 truncate">
                  {user?.role || 'Administrator'}
                </div>
              </div>
            </div>

            <button
              onClick={handleLogout}
              title="Sign Out"
              className="p-1.5 rounded-lg text-white/70 hover:text-white hover:bg-white/10 transition-colors"
              aria-label="Sign out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>

          {/* Bottom Tagline */}
          <div className="relative z-10 pt-1 text-center">
            <p className="text-[11px] font-medium text-[#52DEE5]/90 tracking-wide">
              "Smarter Shopping, Better Business"
            </p>
          </div>
        </div>
      </aside>
    </>
  );
}
