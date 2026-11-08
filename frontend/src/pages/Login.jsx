import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Mail, 
  Lock, 
  Eye, 
  EyeOff, 
  ArrowRight, 
  ShieldCheck,
  Store,
  ShoppingBag,
  Building,
  User as UserIcon,
  Phone,
  MapPin,
  CheckCircle2,
  Clock,
  Sparkles,
  AlertCircle
} from 'lucide-react';
import toast from 'react-hot-toast';
import { useAuth } from '../context/useAuth';
import Logo from '../components/Logo';

const VENDOR_CATEGORIES = [
  'Jewelry & Luxury',
  'Fragrance & Care',
  'Fashion & Apparel',
  'Home & Living',
  'Beauty & Wellness',
  'Accessories',
  'Consumer Electronics',
  'Gourmet & Beverage',
];

export default function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login, registerVendor, registerCustomer, loading } = useAuth();

  // Active Role Tab: 'admin' | 'vendor' | 'customer'
  const [activeTab, setActiveTab] = useState('admin');
  // Form Mode: 'login' | 'register'
  const [isRegisterMode, setIsRegisterMode] = useState(false);

  // Login Form State (Clean empty inputs, no prefilled credentials)
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  // Vendor Registration State
  const [vendorForm, setVendorForm] = useState({
    business_name: '',
    owner_name: '',
    email: '',
    phone: '',
    category: 'Jewelry & Luxury',
    password: '',
    confirm_password: '',
  });
  const [vendorRegistered, setVendorRegistered] = useState(false);

  // Customer Registration State
  const [customerForm, setCustomerForm] = useState({
    full_name: '',
    email: '',
    phone: '',
    address: '',
    city: '',
    password: '',
    confirm_password: '',
  });

  const from = location.state?.from?.pathname || '/';

  // Live password validation helper
  const checkPasswordRules = (pwd) => {
    return {
      length: pwd.length >= 8,
      letter: /[a-zA-Z]/.test(pwd),
      number: /[0-9]/.test(pwd),
    };
  };

  const handleTabChange = (tab) => {
    setActiveTab(tab);
    setIsRegisterMode(false);
    setVendorRegistered(false);
    setEmail('');
    setPassword('');
  };

  // Submit Login
  const handleLoginSubmit = async (e) => {
    e.preventDefault();
    if (!email.trim()) {
      toast.error('Please enter your email address');
      return;
    }
    if (!password) {
      toast.error('Please enter your password');
      return;
    }

    try {
      const user = await login(email, password);
      toast.success(`Welcome back, ${user.name}!`);
      navigate(from, { replace: true });
    } catch (err) {
      const errorMsg = err.response?.data?.detail?.message || err.response?.data?.detail || 'Invalid email or password';
      toast.error(errorMsg);
    }
  };

  // 1-Click Admin Access
  const handleAdminQuickAccess = async () => {
    try {
      setEmail('admin@shopsense.com');
      setPassword('AdminPass123');
      const user = await login('admin@shopsense.com', 'AdminPass123', 'admin');
      toast.success(`Welcome back, ${user.name}!`);
      navigate(from, { replace: true });
    } catch (err) {
      const errorMsg = err.response?.data?.detail?.message || err.response?.data?.detail || 'Admin quick access failed';
      toast.error(errorMsg);
    }
  };


  // Submit Vendor Registration
  const handleVendorRegister = async (e) => {
    e.preventDefault();
    const rules = checkPasswordRules(vendorForm.password);
    if (!rules.length || !rules.letter || !rules.number) {
      toast.error('Password must be at least 8 characters with letters and numbers');
      return;
    }
    if (vendorForm.password !== vendorForm.confirm_password) {
      toast.error('Passwords do not match');
      return;
    }

    try {
      await registerVendor({
        business_name: vendorForm.business_name.trim(),
        owner_name: vendorForm.owner_name.trim(),
        email: vendorForm.email.trim(),
        phone: vendorForm.phone.trim(),
        category: vendorForm.category,
        password: vendorForm.password,
      });

      setVendorRegistered(true);
      toast.success('Registration submitted! Awaiting administrator approval.');
    } catch (err) {
      const errorMsg = err.response?.data?.detail?.message || err.response?.data?.detail || 'Vendor registration failed';
      toast.error(errorMsg);
    }
  };

  // Submit Customer Registration
  const handleCustomerRegister = async (e) => {
    e.preventDefault();
    const rules = checkPasswordRules(customerForm.password);
    if (!rules.length || !rules.letter || !rules.number) {
      toast.error('Password must be at least 8 characters with letters and numbers');
      return;
    }
    if (customerForm.password !== customerForm.confirm_password) {
      toast.error('Passwords do not match');
      return;
    }

    try {
      await registerCustomer({
        full_name: customerForm.full_name.trim(),
        email: customerForm.email.trim(),
        phone: customerForm.phone.trim(),
        address: customerForm.address.trim(),
        city: customerForm.city.trim(),
        password: customerForm.password,
      });

      toast.success('Customer account created successfully!');
      navigate(from, { replace: true });
    } catch (err) {
      const errorMsg = err.response?.data?.detail?.message || err.response?.data?.detail || 'Customer registration failed';
      toast.error(errorMsg);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#F0FCFD] via-[#E0F7F8] to-[#E6FAF9] flex items-center justify-center p-4 sm:p-6 lg:p-8 relative overflow-hidden">
      {/* Background Ambient Glows */}
      <div className="absolute -top-32 -left-32 w-96 h-96 rounded-full bg-[#52DEE5]/20 blur-3xl pointer-events-none" />
      <div className="absolute -bottom-32 -right-32 w-96 h-96 rounded-full bg-[#2BB8BF]/15 blur-3xl pointer-events-none" />

      {/* Main Container Card */}
      <motion.div
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, ease: 'easeOut' }}
        className="w-full max-w-lg bg-white border border-[#BCEEF1] rounded-3xl shadow-[0_16px_40px_rgba(82,222,229,0.12)] p-6 sm:p-8 text-[#6B4A62] relative z-10"
      >
        {/* Branding Logo & Header */}
        <div className="text-center mb-6">
          <div className="flex justify-center mb-2">
            <Logo 
              showText={true} 
              variant="dark" 
              className="w-9 h-9"
              textClassName="text-2xl sm:text-3xl" 
              size={34}
              showSubtitle={false}
            />
          </div>
          <p className="text-xs font-semibold text-[#6B4A62] tracking-normal">
            Multi-Vendor E-Commerce Analytics Platform
          </p>
        </div>

        {/* THREE ROLE TABS: Admin, Vendor, Customer */}
        <div className="grid grid-cols-3 gap-1.5 p-1.5 bg-[#F0FCFD] rounded-2xl border border-[#BCEEF1] mb-6 shadow-2xs">
          <button
            type="button"
            onClick={() => handleTabChange('admin')}
            className={`py-2 px-3 rounded-xl text-xs font-bold transition-all flex items-center justify-center gap-1.5 ${
              activeTab === 'admin'
                ? 'bg-[#0F2C33] text-white shadow-xs'
                : 'text-[#6B4A62] hover:text-[#0F2C33] hover:bg-white/60'
            }`}
          >
            <ShieldCheck className="w-3.5 h-3.5 text-[#52DEE5]" />
            <span>Admin</span>
          </button>

          <button
            type="button"
            onClick={() => handleTabChange('vendor')}
            className={`py-2 px-3 rounded-xl text-xs font-bold transition-all flex items-center justify-center gap-1.5 ${
              activeTab === 'vendor'
                ? 'bg-[#0F2C33] text-white shadow-xs'
                : 'text-[#6B4A62] hover:text-[#0F2C33] hover:bg-white/60'
            }`}
          >
            <Store className="w-3.5 h-3.5 text-[#52DEE5]" />
            <span>Vendor</span>
          </button>

          <button
            type="button"
            onClick={() => handleTabChange('customer')}
            className={`py-2 px-3 rounded-xl text-xs font-bold transition-all flex items-center justify-center gap-1.5 ${
              activeTab === 'customer'
                ? 'bg-[#0F2C33] text-white shadow-xs'
                : 'text-[#6B4A62] hover:text-[#0F2C33] hover:bg-white/60'
            }`}
          >
            <ShoppingBag className="w-3.5 h-3.5 text-[#52DEE5]" />
            <span>Customer</span>
          </button>
        </div>

        {/* TAB 1: ADMIN LOGIN (No registration) */}
        {activeTab === 'admin' && (
          <form onSubmit={handleLoginSubmit} className="space-y-4">
            <div className="p-3 rounded-xl bg-[#F0FCFD] border border-[#BCEEF1] text-[11px] text-[#2BB8BF] font-medium flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-[#52DEE5] shrink-0" />
              <span>Administrator Portal: Full marketplace control & intelligence.</span>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-[#A98AA0] mb-1.5">
                Admin Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-[#52DEE5] absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="admin@shopsense.com"
                  className="w-full pl-10 pr-4 py-2.5 bg-[#F0FCFD]/50 border border-[#BCEEF1] rounded-xl text-sm text-[#3B0A33] placeholder-[#A98AA0] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20 focus:border-[#52DEE5] transition-all"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-[#A98AA0] mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-[#52DEE5] absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full pl-10 pr-10 py-2.5 bg-[#F0FCFD]/50 border border-[#BCEEF1] rounded-xl text-sm text-[#3B0A33] placeholder-[#A98AA0] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20 focus:border-[#52DEE5] transition-all"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="p-1 text-[#A98AA0] hover:text-[#3B0A33] absolute right-3 top-1/2 -translate-y-1/2"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full mt-2 py-3 px-4 rounded-xl bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-[#0F2C33] font-bold text-sm shadow-md hover:shadow-cyan-400/20 transition-all flex items-center justify-center gap-2 disabled:opacity-60"
            >
              {loading ? <span>Verifying Credentials...</span> : <span>Sign In as Admin</span>}
              <ArrowRight className="w-4 h-4" />
            </button>

            {/* 1-Click Admin Access */}
            <div className="pt-3 border-t border-[#BCEEF1]/60 mt-3">
              <button
                type="button"
                id="one-click-admin-btn"
                onClick={handleAdminQuickAccess}
                disabled={loading}
                className="w-full py-2.5 px-4 rounded-xl border border-[#BCEEF1] bg-[#F0FCFD] hover:bg-[#E0F7F8] text-[#0F2C33] font-bold text-xs transition-all flex items-center justify-center gap-2 group shadow-xs hover:border-[#52DEE5] hover:shadow-cyan-400/10 disabled:opacity-60"
              >
                <ShieldCheck className="w-4 h-4 text-[#52DEE5] group-hover:scale-110 transition-transform" />
                <span>1-Click Admin Access</span>
              </button>
            </div>
          </form>
        )}

        {/* TAB 2: VENDOR LOGIN & REGISTRATION */}
        {activeTab === 'vendor' && (
          <div>
            {vendorRegistered ? (
              <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="text-center p-6 space-y-4 rounded-2xl bg-cyan-50/60 border border-cyan-200"
              >
                <div className="w-12 h-12 rounded-full bg-[#52DEE5] text-[#0F2C33] flex items-center justify-center mx-auto shadow-md">
                  <CheckCircle2 className="w-6 h-6" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-[#3B0A33]">Registered. Waiting for admin approval</h3>
                  <p className="text-xs text-[#6B4A62] mt-1.5 leading-relaxed">
                    Your vendor merchant profile has been recorded with status <strong>"pending"</strong>. 
                    An administrator will review and approve your account shortly.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setVendorRegistered(false);
                    setIsRegisterMode(false);
                  }}
                  className="px-5 py-2 rounded-xl bg-[#0F2C33] text-white text-xs font-semibold hover:bg-[#14363E] transition-all"
                >
                  Return to Vendor Sign In
                </button>
              </motion.div>
            ) : isRegisterMode ? (
              /* VENDOR REGISTRATION FORM */
              <form onSubmit={handleVendorRegister} className="space-y-3.5">
                <div className="flex items-center justify-between pb-1 border-b border-[#BCEEF1]/60">
                  <h3 className="font-heading font-bold text-sm text-[#3B0A33]">Vendor Partner Registration</h3>
                  <button
                    type="button"
                    onClick={() => setIsRegisterMode(false)}
                    className="text-xs font-semibold text-[#52DEE5] hover:underline"
                  >
                    Back to Sign In
                  </button>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Business Name *</label>
                    <div className="relative">
                      <Building className="w-3.5 h-3.5 text-[#52DEE5] absolute left-3 top-1/2 -translate-y-1/2" />
                      <input
                        type="text"
                        required
                        value={vendorForm.business_name}
                        onChange={(e) => setVendorForm({ ...vendorForm, business_name: e.target.value })}
                        placeholder="e.g. Royal Silks Co"
                        className="w-full pl-9 pr-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Owner Name *</label>
                    <div className="relative">
                      <UserIcon className="w-3.5 h-3.5 text-[#52DEE5] absolute left-3 top-1/2 -translate-y-1/2" />
                      <input
                        type="text"
                        required
                        value={vendorForm.owner_name}
                        onChange={(e) => setVendorForm({ ...vendorForm, owner_name: e.target.value })}
                        placeholder="e.g. Ramesh Patel"
                        className="w-full pl-9 pr-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                      />
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Email Address *</label>
                    <input
                      type="email"
                      required
                      value={vendorForm.email}
                      onChange={(e) => setVendorForm({ ...vendorForm, email: e.target.value })}
                      placeholder="merchant@example.com"
                      className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Phone Number *</label>
                    <input
                      type="text"
                      required
                      value={vendorForm.phone}
                      onChange={(e) => setVendorForm({ ...vendorForm, phone: e.target.value })}
                      placeholder="+91 98765 43210"
                      className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Primary Category *</label>
                  <select
                    value={vendorForm.category}
                    onChange={(e) => setVendorForm({ ...vendorForm, category: e.target.value })}
                    className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                  >
                    {VENDOR_CATEGORIES.map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Password *</label>
                    <input
                      type="password"
                      required
                      value={vendorForm.password}
                      onChange={(e) => setVendorForm({ ...vendorForm, password: e.target.value })}
                      placeholder="Min 8 chars (letters + nums)"
                      className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Confirm Password *</label>
                    <input
                      type="password"
                      required
                      value={vendorForm.confirm_password}
                      onChange={(e) => setVendorForm({ ...vendorForm, confirm_password: e.target.value })}
                      placeholder="Repeat password"
                      className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                    />
                  </div>
                </div>

                {/* Live Validation Pill */}
                {vendorForm.password && (
                  <div className="p-2 rounded-xl bg-[#F0FCFD] border border-[#BCEEF1] text-[10px] space-y-0.5">
                    <div className={vendorForm.password.length >= 8 ? 'text-emerald-600 font-semibold' : 'text-[#A98AA0]'}>
                      • At least 8 characters ({vendorForm.password.length}/8)
                    </div>
                    <div className={/[a-zA-Z]/.test(vendorForm.password) && /[0-9]/.test(vendorForm.password) ? 'text-emerald-600 font-semibold' : 'text-[#A98AA0]'}>
                      • Contains letters and numbers
                    </div>
                    {vendorForm.confirm_password && (
                      <div className={vendorForm.password === vendorForm.confirm_password ? 'text-emerald-600 font-semibold' : 'text-rose-600'}>
                        • {vendorForm.password === vendorForm.confirm_password ? 'Passwords match' : 'Passwords do not match'}
                      </div>
                    )}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2.5 px-4 rounded-xl bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-[#0F2C33] font-bold text-xs shadow-md transition-all disabled:opacity-60"
                >
                  {loading ? 'Submitting Application...' : 'Register as Vendor'}
                </button>
              </form>
            ) : (
              /* VENDOR LOGIN FORM */
              <form onSubmit={handleLoginSubmit} className="space-y-4">
                <div className="p-3 rounded-xl bg-[#F0FCFD] border border-[#BCEEF1] text-[11px] text-[#2BB8BF] font-medium flex items-center gap-2">
                  <Store className="w-4 h-4 text-[#52DEE5] shrink-0" />
                  <span>Vendor Portal: Manage catalog, inventory, and sales settlements.</span>
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-[#A98AA0] mb-1.5">
                    Vendor Email Address
                  </label>
                  <div className="relative">
                    <Mail className="w-4 h-4 text-[#52DEE5] absolute left-3.5 top-1/2 -translate-y-1/2" />
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="vendor@shopsense.com"
                      className="w-full pl-10 pr-4 py-2.5 bg-[#F0FCFD]/50 border border-[#BCEEF1] rounded-xl text-sm text-[#3B0A33] placeholder-[#A98AA0] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20 focus:border-[#52DEE5] transition-all"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-[#A98AA0] mb-1.5">
                    Password
                  </label>
                  <div className="relative">
                    <Lock className="w-4 h-4 text-[#52DEE5] absolute left-3.5 top-1/2 -translate-y-1/2" />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••••••"
                      className="w-full pl-10 pr-10 py-2.5 bg-[#F0FCFD]/50 border border-[#BCEEF1] rounded-xl text-sm text-[#3B0A33] placeholder-[#A98AA0] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20 focus:border-[#52DEE5] transition-all"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="p-1 text-[#A98AA0] hover:text-[#3B0A33] absolute right-3 top-1/2 -translate-y-1/2"
                    >
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-3 px-4 rounded-xl bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-[#0F2C33] font-bold text-sm shadow-md transition-all flex items-center justify-center gap-2 disabled:opacity-60"
                >
                  {loading ? <span>Verifying...</span> : <span>Sign In to Vendor Portal</span>}
                  <ArrowRight className="w-4 h-4" />
                </button>

                <div className="text-center pt-2">
                  <span className="text-xs text-[#6B4A62]">Want to sell on ShopSense? </span>
                  <button
                    type="button"
                    onClick={() => setIsRegisterMode(true)}
                    className="text-xs font-bold text-[#2BB8BF] hover:underline"
                  >
                    Register as a Vendor
                  </button>
                </div>
              </form>
            )}
          </div>
        )}

        {/* TAB 3: CUSTOMER LOGIN & REGISTRATION */}
        {activeTab === 'customer' && (
          <div>
            {isRegisterMode ? (
              /* CUSTOMER REGISTRATION FORM */
              <form onSubmit={handleCustomerRegister} className="space-y-3.5">
                <div className="flex items-center justify-between pb-1 border-b border-[#BCEEF1]/60">
                  <h3 className="font-heading font-bold text-sm text-[#3B0A33]">Create Customer Account</h3>
                  <button
                    type="button"
                    onClick={() => setIsRegisterMode(false)}
                    className="text-xs font-semibold text-[#52DEE5] hover:underline"
                  >
                    Back to Sign In
                  </button>
                </div>

                <div>
                  <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Full Name *</label>
                  <input
                    type="text"
                    required
                    value={customerForm.full_name}
                    onChange={(e) => setCustomerForm({ ...customerForm, full_name: e.target.value })}
                    placeholder="e.g. Aditi Sharma"
                    className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Email Address *</label>
                    <input
                      type="email"
                      required
                      value={customerForm.email}
                      onChange={(e) => setCustomerForm({ ...customerForm, email: e.target.value })}
                      placeholder="aditi@example.com"
                      className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Phone Number</label>
                    <input
                      type="text"
                      value={customerForm.phone}
                      onChange={(e) => setCustomerForm({ ...customerForm, phone: e.target.value })}
                      placeholder="+91 98765 43210"
                      className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Delivery Address</label>
                    <input
                      type="text"
                      value={customerForm.address}
                      onChange={(e) => setCustomerForm({ ...customerForm, address: e.target.value })}
                      placeholder="e.g. Bandra West"
                      className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">City</label>
                    <input
                      type="text"
                      value={customerForm.city}
                      onChange={(e) => setCustomerForm({ ...customerForm, city: e.target.value })}
                      placeholder="e.g. Mumbai"
                      className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Password *</label>
                    <input
                      type="password"
                      required
                      value={customerForm.password}
                      onChange={(e) => setCustomerForm({ ...customerForm, password: e.target.value })}
                      placeholder="Min 8 chars"
                      className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] font-semibold text-[#A98AA0] mb-1">Confirm Password *</label>
                    <input
                      type="password"
                      required
                      value={customerForm.confirm_password}
                      onChange={(e) => setCustomerForm({ ...customerForm, confirm_password: e.target.value })}
                      placeholder="Repeat password"
                      className="w-full px-3 py-2 text-xs bg-[#F0FCFD]/40 border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20"
                    />
                  </div>
                </div>

                {/* Live Validation Pill */}
                {customerForm.password && (
                  <div className="p-2 rounded-xl bg-[#F0FCFD] border border-[#BCEEF1] text-[10px] space-y-0.5">
                    <div className={customerForm.password.length >= 8 ? 'text-emerald-600 font-semibold' : 'text-[#A98AA0]'}>
                      • At least 8 characters ({customerForm.password.length}/8)
                    </div>
                    <div className={/[a-zA-Z]/.test(customerForm.password) && /[0-9]/.test(customerForm.password) ? 'text-emerald-600 font-semibold' : 'text-[#A98AA0]'}>
                      • Contains letters and numbers
                    </div>
                    {customerForm.confirm_password && (
                      <div className={customerForm.password === customerForm.confirm_password ? 'text-emerald-600 font-semibold' : 'text-rose-600'}>
                        • {customerForm.password === customerForm.confirm_password ? 'Passwords match' : 'Passwords do not match'}
                      </div>
                    )}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2.5 px-4 rounded-xl bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-[#0F2C33] font-bold text-xs shadow-md transition-all disabled:opacity-60"
                >
                  {loading ? 'Creating Account...' : 'Register as Customer'}
                </button>
              </form>
            ) : (
              /* CUSTOMER LOGIN FORM */
              <form onSubmit={handleLoginSubmit} className="space-y-4">
                <div className="p-3 rounded-xl bg-[#F0FCFD] border border-[#BCEEF1] text-[11px] text-[#2BB8BF] font-medium flex items-center gap-2">
                  <ShoppingBag className="w-4 h-4 text-[#52DEE5] shrink-0" />
                  <span>Customer Shop: Personalized AI recommendations and order tracking.</span>
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-[#A98AA0] mb-1.5">
                    Customer Email Address
                  </label>
                  <div className="relative">
                    <Mail className="w-4 h-4 text-[#52DEE5] absolute left-3.5 top-1/2 -translate-y-1/2" />
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="customer@shopsense.com"
                      className="w-full pl-10 pr-4 py-2.5 bg-[#F0FCFD]/50 border border-[#BCEEF1] rounded-xl text-sm text-[#3B0A33] placeholder-[#A98AA0] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20 focus:border-[#52DEE5] transition-all"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-[#A98AA0] mb-1.5">
                    Password
                  </label>
                  <div className="relative">
                    <Lock className="w-4 h-4 text-[#52DEE5] absolute left-3.5 top-1/2 -translate-y-1/2" />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••••••"
                      className="w-full pl-10 pr-10 py-2.5 bg-[#F0FCFD]/50 border border-[#BCEEF1] rounded-xl text-sm text-[#3B0A33] placeholder-[#A98AA0] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20 focus:border-[#52DEE5] transition-all"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="p-1 text-[#A98AA0] hover:text-[#3B0A33] absolute right-3 top-1/2 -translate-y-1/2"
                    >
                      {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                    </button>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-3 px-4 rounded-xl bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-[#0F2C33] font-bold text-sm shadow-md transition-all flex items-center justify-center gap-2 disabled:opacity-60"
                >
                  {loading ? <span>Authenticating...</span> : <span>Sign In as Customer</span>}
                  <ArrowRight className="w-4 h-4" />
                </button>

                <div className="text-center pt-2">
                  <span className="text-xs text-[#6B4A62]">New to ShopSense? </span>
                  <button
                    type="button"
                    onClick={() => setIsRegisterMode(true)}
                    className="text-xs font-bold text-[#2BB8BF] hover:underline"
                  >
                    Create a Customer Account
                  </button>
                </div>
              </form>
            )}
          </div>
        )}
      </motion.div>
    </div>
  );
}
