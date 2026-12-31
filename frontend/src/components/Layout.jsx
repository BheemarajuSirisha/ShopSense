import React, { useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import Sidebar from './Sidebar';
import Header from './Header';

import { useAuth } from '../context/useAuth';
import { Clock, AlertCircle } from 'lucide-react';

const PAGE_TITLES = {
  '/': 'Executive Dashboard',
  '/vendors': 'Vendor Management',
  '/products': 'Product Catalog',
  '/inventory': 'Warehouse Inventory',
  '/forecasting': 'Demand Forecasting',
  '/customer-analytics': 'Customer Analytics',
  '/recommendations': 'Recommendation Analytics',
  '/analytics': 'Performance Analytics',
  '/reports': 'Financial Reports',
  '/settings': 'System Settings',
  '/transactions': 'Transactions Ledger',
};

export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const location = useLocation();
  const { user } = useAuth();

  const isVendor = user?.tokenRole === 'vendor';
  const vendorStatus = user?.vendor_status || 'approved';
  const isPending = isVendor && vendorStatus === 'pending';
  const isSuspended = isVendor && vendorStatus === 'suspended';

  const currentTitle = PAGE_TITLES[location.pathname] || 'ShopSense Analytics';

  return (
    <div className="min-h-screen bg-white flex text-[#6B4A62]">
      {/* Toast Notifications Provider in Plum Magenta Palette */}
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 4000,
          style: {
            background: '#FFFFFF',
            color: '#3B0A33',
            border: '1px solid #BCEEF1',
            borderRadius: '1rem',
            boxShadow: '0 8px 24px rgba(82, 222, 229, 0.12)',
            fontFamily: 'Poppins, sans-serif',
            fontSize: '13px',
            fontWeight: '500',
          },
        }}
      />

      {/* Persistent / Responsive Sidebar */}
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 lg:pl-64 transition-all">
        <Header
          onOpenSidebar={() => setSidebarOpen(true)}
          title={currentTitle}
        />

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {/* Vendor Pending Status Banner */}
          {isPending && (
            <div className="mb-6 p-4 rounded-2xl bg-amber-50 border border-amber-200 text-amber-900 flex items-start gap-3 shadow-xs">
              <Clock className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
              <div className="text-xs">
                <p className="font-bold">Vendor Account Status: Pending Approval</p>
                <p className="mt-0.5 text-amber-800 leading-relaxed">
                  Your merchant registration has been recorded and is currently awaiting administrator review. 
                  You can inspect your dashboard, but catalog modifications and inventory restocks are restricted until approved.
                </p>
              </div>
            </div>
          )}

          {/* Vendor Suspended Status Banner */}
          {isSuspended && (
            <div className="mb-6 p-4 rounded-2xl bg-rose-50 border border-rose-200 text-rose-900 flex items-start gap-3 shadow-xs">
              <AlertCircle className="w-5 h-5 text-rose-600 shrink-0 mt-0.5" />
              <div className="text-xs">
                <p className="font-bold">Vendor Account Status: Suspended</p>
                <p className="mt-0.5 text-rose-800 leading-relaxed">
                  Your merchant partner account has been suspended by the platform administrator. 
                  Editing catalog items and recording sales are disabled.
                </p>
              </div>
            </div>
          )}

          <Outlet />
        </main>

        <footer className="py-6 px-8 border-t border-[#BCEEF1] text-center text-xs text-[#A98AA0] bg-white">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-2 max-w-7xl mx-auto">
            <span className="font-heading">
              <strong className="text-[#52DEE5]">ShopSense</strong> – Multi-Vendor E-Commerce Analytics Platform
            </span>
            <span className="text-[11px] text-[#A98AA0]">
              PostgreSQL • FastAPI • React 19 • Plum Magenta Blush Design System
            </span>
          </div>
        </footer>
      </div>
    </div>
  );
}
