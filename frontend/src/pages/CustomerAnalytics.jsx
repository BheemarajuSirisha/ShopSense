import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { 
  Users, 
  ShoppingBag, 
  Award, 
  AlertCircle, 
  CheckCircle2, 
  TrendingUp, 
  ShieldCheck, 
  RefreshCw,
  Info,
  DollarSign,
  HeartHandshake
} from 'lucide-react';
import { 
  ResponsiveContainer, 
  PieChart, 
  Pie, 
  Cell, 
  Tooltip, 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid 
} from 'recharts';
import toast from 'react-hot-toast';
import { analyticsApi, vendorsApi } from '../api';
import { useAuth } from '../context/useAuth';
import EmptyState from '../components/EmptyState';

const SEGMENT_COLORS = {
  'High-Value': '#2BB8BF',
  'Regular': '#52DEE5',
  'Occasional': '#A98AA0',
  'At-Risk': '#F43F5E',
};

export default function CustomerAnalytics() {
  const { user } = useAuth();
  const role = (user?.tokenRole || (user?.role?.toLowerCase().includes('merchant') || user?.role?.toLowerCase().includes('vendor') ? 'vendor' : (user?.role?.toLowerCase().includes('customer') ? 'customer' : 'admin')));

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedVendor, setSelectedVendor] = useState(role === 'vendor' ? String(user?.vendor_id || 1) : 'all');
  const [vendorsList, setVendorsList] = useState([]);

  useEffect(() => {
    if (role === 'admin') {
      vendorsApi.getAll().then((res) => setVendorsList(res || [])).catch(() => {});
    }
  }, [role]);

  const loadAnalytics = async () => {
    setLoading(true);
    try {
      const params = {};
      if (selectedVendor !== 'all') params.vendor_id = parseInt(selectedVendor, 10);
      const res = await analyticsApi.getCustomers(params);
      setData(res);
    } catch {
      toast.error('Failed to load customer analytics');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, [selectedVendor, role]);

  // If customer persona: render customer's private insights
  if (role === 'customer') {
    return (
      <div className="space-y-6 pb-12 max-w-4xl mx-auto">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-[#3B0A33]">My Shopping Insights</h1>
            <p className="text-xs text-[#A98AA0] mt-0.5">Private overview of your orders and personalized loyalty status</p>
          </div>
          <span className="px-3 py-1 rounded-full text-xs font-bold bg-[#E0F7F8] text-[#2BB8BF] border border-[#BCEEF1]">
            Customer Private View
          </span>
        </div>

        {/* Customer Self-View Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="p-5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
            <span className="text-[11px] uppercase font-bold text-[#A98AA0]">Loyalty Segment</span>
            <div className="mt-2 text-xl font-bold text-[#2BB8BF]">
              {data?.customer_segment || 'High-Value VIP'}
            </div>
            <p className="text-[11px] text-[#A98AA0] mt-1">Based on shopping patterns</p>
          </div>

          <div className="p-5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
            <span className="text-[11px] uppercase font-bold text-[#A98AA0]">Total Orders</span>
            <div className="mt-2 text-2xl font-bold text-[#3B0A33]">
              {data?.total_orders || 0}
            </div>
            <p className="text-[11px] text-[#A98AA0] mt-1">Completed purchases</p>
          </div>

          <div className="p-5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
            <span className="text-[11px] uppercase font-bold text-[#A98AA0]">Total Lifetime Spent</span>
            <div className="mt-2 text-2xl font-bold text-[#2BB8BF]">
              ₹{(data?.total_spent || 0).toLocaleString()}
            </div>
            <p className="text-[11px] text-[#A98AA0] mt-1">AOV: ₹{(data?.average_order_value || 0).toLocaleString()}</p>
          </div>
        </div>

        {/* Recent Purchases */}
        <div className="p-5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs space-y-4">
          <h2 className="text-sm font-bold text-[#3B0A33]">Recent Purchase History</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#BCEEF1] text-[11px] uppercase font-bold text-[#A98AA0]">
                  <th className="py-2.5 px-3">Date</th>
                  <th className="py-2.5 px-3">Product</th>
                  <th className="py-2.5 px-3">Category</th>
                  <th className="py-2.5 px-3">Qty</th>
                  <th className="py-2.5 px-3">Amount</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#BCEEF1]/50 text-[#6B4A62]">
                {(data?.recent_orders || []).map((o, idx) => (
                  <tr key={idx} className="hover:bg-[#F0FCFD]/50">
                    <td className="py-2.5 px-3">{o.date}</td>
                    <td className="py-2.5 px-3 font-semibold text-[#3B0A33]">{o.product_name}</td>
                    <td className="py-2.5 px-3">{o.category}</td>
                    <td className="py-2.5 px-3">{o.quantity}</td>
                    <td className="py-2.5 px-3 font-bold text-[#2BB8BF]">₹{o.amount.toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  // Admin & Vendor Views
  const segments = data?.segment_distribution || [];
  const silhouette = data?.silhouette_evaluation || {};

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-[#3B0A33] tracking-tight">
              Customer Analytics & K-Means Segmentation
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#E0F7F8] text-[#2BB8BF] border border-[#BCEEF1]">
              Clustering ML
            </span>
          </div>
          <p className="text-xs text-[#A98AA0] mt-0.5">
            Behavioral analysis: RFM (Recency, Frequency, Monetary) with StandardScaler normalization
          </p>
        </div>

        {/* Filter and refresh */}
        <div className="flex items-center gap-2.5">
          {role === 'admin' && (
            <select
              value={selectedVendor}
              onChange={(e) => setSelectedVendor(e.target.value)}
              className="text-xs bg-white border border-[#BCEEF1] text-[#3B0A33] rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/30 shadow-xs"
            >
              <option value="all">Marketplace-Wide (All Customers)</option>
              {vendorsList.map((v) => (
                <option key={v.vendor_id} value={v.vendor_id}>{v.business_name}</option>
              ))}
            </select>
          )}

          <button
            onClick={loadAnalytics}
            disabled={loading}
            className="p-2 rounded-xl border border-[#BCEEF1] bg-white hover:bg-[#F0FCFD] text-[#2BB8BF] transition-colors shadow-xs"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Privacy Notice Banner */}
      {data?.privacy_notice && (
        <div className="p-3.5 rounded-2xl bg-[#F0FCFD] border border-[#BCEEF1] flex items-center gap-2.5 text-xs text-[#0F2C33]">
          <ShieldCheck className="w-4 h-4 text-[#2BB8BF] shrink-0" />
          <span>{data.privacy_notice}</span>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[11px] uppercase font-bold tracking-wider text-[#A98AA0]">Customers Analyzed</span>
          <div className="mt-2 text-2xl font-bold text-[#3B0A33]">
            {loading ? '...' : data?.total_customers_analyzed || 0}
          </div>
          <p className="text-[11px] text-[#A98AA0] mt-1">Unique active purchasers</p>
        </div>

        <div className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[11px] uppercase font-bold tracking-wider text-[#A98AA0]">Total Customer Spending</span>
          <div className="mt-2 text-2xl font-bold text-[#2BB8BF]">
            {loading ? '...' : `₹${(data?.total_spending || 0).toLocaleString()}`}
          </div>
          <p className="text-[11px] text-[#A98AA0] mt-1">Cumulative sales volume</p>
        </div>

        <div className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[11px] uppercase font-bold tracking-wider text-[#A98AA0]">Average Order Value</span>
          <div className="mt-2 text-2xl font-bold text-[#3B0A33]">
            {loading ? '...' : `₹${(data?.average_order_value || 0).toLocaleString()}`}
          </div>
          <p className="text-[11px] text-[#A98AA0] mt-1">Revenue per order</p>
        </div>

        <div className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[11px] uppercase font-bold tracking-wider text-[#A98AA0]">Orders / Customer</span>
          <div className="mt-2 text-2xl font-bold text-[#3B0A33]">
            {loading ? '...' : data?.average_orders_per_customer || 0}
          </div>
          <p className="text-[11px] text-[#A98AA0] mt-1">Repeat purchase velocity</p>
        </div>
      </div>

      {/* Silhouette Evaluation Card */}
      <div className="p-5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs space-y-2">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div className="flex items-center gap-2">
            <Award className="w-5 h-5 text-[#52DEE5]" />
            <h2 className="text-sm font-bold text-[#3B0A33]">
              K-Means Cluster Quality (Silhouette Analysis: k={silhouette.k || 4})
            </h2>
          </div>
          <div>
            {silhouette.target_met ? (
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-emerald-50 border border-emerald-200 text-emerald-700">
                <CheckCircle2 className="w-3.5 h-3.5" /> Target Met (Score: {silhouette.score} ≥ 0.85)
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-amber-50 border border-amber-200 text-amber-700">
                <AlertCircle className="w-3.5 h-3.5" /> Target Not Met (Score: {silhouette.score} vs 0.85 Target)
              </span>
            )}
          </div>
        </div>
        <p className="text-xs text-[#6B4A62] bg-[#F0FCFD] p-3 rounded-xl border border-[#BCEEF1] leading-relaxed">
          {silhouette.explanation || 'Silhouette score reflects cluster compactness and separation across normalized customer spend and frequency.'}
        </p>
      </div>

      {/* Segment Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {segments.map((seg, idx) => {
          const color = SEGMENT_COLORS[seg.segment_name] || '#2BB8BF';
          return (
            <motion.div
              key={idx}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs space-y-3 relative overflow-hidden"
            >
              <div className="flex items-center justify-between">
                <span
                  className="px-2.5 py-1 rounded-full text-xs font-bold text-white shadow-xs"
                  style={{ backgroundColor: color }}
                >
                  {seg.segment_name}
                </span>
                <span className="text-xs font-bold text-[#3B0A33]">{seg.share_percentage}% share</span>
              </div>

              <div className="space-y-1 pt-1 text-xs text-[#6B4A62]">
                <div className="flex justify-between">
                  <span>Customer Count:</span>
                  <span className="font-semibold text-[#3B0A33]">{seg.customer_count}</span>
                </div>
                <div className="flex justify-between">
                  <span>Avg Total Spend:</span>
                  <span className="font-bold text-[#2BB8BF]">₹{seg.average_spent?.toLocaleString()}</span>
                </div>
                <div className="flex justify-between">
                  <span>Avg Orders:</span>
                  <span className="font-semibold text-[#3B0A33]">{seg.average_orders}</span>
                </div>
                <div className="flex justify-between">
                  <span>Avg Recency:</span>
                  <span className="font-semibold text-[#3B0A33]">{seg.average_recency_days} days ago</span>
                </div>
              </div>

              <div className="pt-2 border-t border-[#BCEEF1]/60">
                <p className="text-[10px] uppercase font-bold text-[#A98AA0] tracking-wider mb-0.5">Strategy:</p>
                <p className="text-[11px] text-[#6B4A62] leading-tight">{seg.recommended_strategy}</p>
              </div>
            </motion.div>
          );
        })}
      </div>

      {/* Charts Section: Segment Pie & Category Bar */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Segment Distribution Pie */}
        <div className="p-5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs space-y-3">
          <h3 className="text-sm font-bold text-[#3B0A33]">Customer Segment Distribution</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={segments}
                  dataKey="customer_count"
                  nameKey="segment_name"
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={80}
                  paddingAngle={4}
                >
                  {segments.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={SEGMENT_COLORS[entry.segment_name] || '#2BB8BF'} />
                  ))}
                </Pie>
                <Tooltip
                  formatter={(val, name, item) => [`${val} customers (${item.payload.share_percentage}%)`, name]}
                  contentStyle={{ backgroundColor: '#0F2C33', borderRadius: '12px', color: '#fff', fontSize: '12px' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Category Preferences Bar */}
        <div className="p-5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs space-y-3">
          <h3 className="text-sm font-bold text-[#3B0A33]">Category Affinity Distribution</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.category_preferences || []} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E0F7F8" />
                <XAxis dataKey="category" tick={{ fontSize: 10, fill: '#6B4A62' }} interval={0} angle={-15} textAnchor="end" />
                <YAxis tick={{ fontSize: 10, fill: '#6B4A62' }} />
                <Tooltip
                  formatter={(val) => [`${val} Customers`, 'Affinity']}
                  contentStyle={{ backgroundColor: '#0F2C33', borderRadius: '12px', color: '#fff', fontSize: '12px' }}
                />
                <Bar dataKey="customer_count" fill="#52DEE5" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Top Customers Leaderboard */}
      <div className="p-5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-[#3B0A33]">
            {role === 'vendor' ? 'Top Purchasing Customers (Anonymized)' : 'Top Customer Leaderboard'}
          </h3>
          <span className="text-xs text-[#A98AA0]">Ranked by total lifetime spend</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#BCEEF1] text-[11px] uppercase font-bold text-[#A98AA0]">
                <th className="py-2.5 px-3">Customer ID / Name</th>
                <th className="py-2.5 px-3">Location</th>
                <th className="py-2.5 px-3">Orders</th>
                <th className="py-2.5 px-3">Total Spent</th>
                <th className="py-2.5 px-3">AOV</th>
                <th className="py-2.5 px-3">Segment</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#BCEEF1]/50 text-[#6B4A62]">
              {(data?.top_customers || []).map((c, idx) => (
                <tr key={idx} className="hover:bg-[#F0FCFD]/50 transition-colors">
                  <td className="py-2.5 px-3 font-semibold text-[#3B0A33]">
                    {c.name ? `${c.name} (${c.email})` : c.customer_id}
                  </td>
                  <td className="py-2.5 px-3">{c.location}</td>
                  <td className="py-2.5 px-3 font-semibold">{c.total_orders}</td>
                  <td className="py-2.5 px-3 font-bold text-[#2BB8BF]">₹{c.total_spent?.toLocaleString()}</td>
                  <td className="py-2.5 px-3">₹{c.average_order_value?.toLocaleString()}</td>
                  <td className="py-2.5 px-3">
                    <span
                      className="px-2 py-0.5 rounded-full text-[10px] font-bold text-white shadow-2xs"
                      style={{ backgroundColor: SEGMENT_COLORS[c.segment] || '#2BB8BF' }}
                    >
                      {c.segment}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
