import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { 
  AlertTriangle, 
  Warehouse as WarehouseIcon, 
  Boxes, 
  Edit3, 
  CheckCircle2, 
  RefreshCw,
  Search,
  RotateCw,
  PlusCircle,
  Truck,
  History,
  TrendingUp,
  AlertCircle,
  Check,
  ShieldCheck,
  PackageCheck
} from 'lucide-react';
import toast from 'react-hot-toast';
import Modal from '../components/Modal';
import { TableSkeleton } from '../components/SkeletonLoader';
import EmptyState from '../components/EmptyState';
import { inventoryApi, vendorsApi } from '../api';
import { useAuth } from '../context/useAuth';

export default function Inventory() {
  const { user } = useAuth();
  const isVendor = user?.tokenRole === 'vendor' || user?.role?.toLowerCase().includes('merchant') || user?.role?.toLowerCase().includes('vendor');

  const [activeTab, setActiveTab] = useState('inventory'); // 'inventory', 'replenishment', 'alerts', 'movements'
  const [loading, setLoading] = useState(true);

  // Filters
  const [warehouseFilter, setWarehouseFilter] = useState('All');
  const [categoryFilter, setCategoryFilter] = useState('All');
  const [selectedVendor, setSelectedVendor] = useState(isVendor ? String(user?.vendor_id || 1) : 'all');
  const [search, setSearch] = useState('');
  const [lowStockOnly, setLowStockOnly] = useState(false);

  // Data states
  const [inventoryList, setInventoryList] = useState([]);
  const [turnoverData, setTurnoverData] = useState(null);
  const [replenishmentList, setReplenishmentList] = useState([]);
  const [alertsList, setAlertsList] = useState([]);
  const [movementsList, setMovementsList] = useState([]);
  const [warehousesList, setWarehousesList] = useState([]);
  const [vendorsList, setVendorsList] = useState([]);

  // Restock Modal
  const [isRestockOpen, setIsRestockOpen] = useState(false);
  const [selectedProductForRestock, setSelectedProductForRestock] = useState(null);
  const [restockAmount, setRestockAmount] = useState('25');
  const [restockNotes, setRestockNotes] = useState('');
  const [confirmingRestock, setConfirmingRestock] = useState(false);

  // Load static filter options (warehouses, vendors)
  useEffect(() => {
    inventoryApi.getWarehouses().then((res) => setWarehousesList(res || [])).catch(() => {});
    if (!isVendor) {
      vendorsApi.getAll().then((res) => setVendorsList(res || [])).catch(() => {});
    }
  }, [isVendor]);

  // Load data according to active tab
  const loadData = async () => {
    setLoading(true);
    try {
      const vendorParam = selectedVendor !== 'all' ? parseInt(selectedVendor, 10) : undefined;
      const params = {};
      if (vendorParam) params.vendor_id = vendorParam;
      if (warehouseFilter !== 'All') params.warehouse = warehouseFilter;
      if (categoryFilter !== 'All') params.category = categoryFilter;
      if (lowStockOnly) params.low_stock = true;
      if (search.trim()) params.search = search.trim();

      if (activeTab === 'inventory') {
        const [invRes, turnRes] = await Promise.all([
          inventoryApi.getAll(params),
          inventoryApi.getTurnover({ vendor_id: vendorParam })
        ]);
        setInventoryList(invRes || []);
        setTurnoverData(turnRes || {});
      } else if (activeTab === 'replenishment') {
        const res = await inventoryApi.getReplenishment({ vendor_id: vendorParam });
        setReplenishmentList(res || []);
      } else if (activeTab === 'alerts') {
        const res = await inventoryApi.getAlerts({ vendor_id: vendorParam });
        setAlertsList(res || []);
      } else if (activeTab === 'movements') {
        const res = await inventoryApi.getMovements({ vendor_id: vendorParam, limit: 100 });
        setMovementsList(res || []);
      }
    } catch {
      toast.error('Failed to load inventory intelligence data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [activeTab, warehouseFilter, categoryFilter, selectedVendor, lowStockOnly, search]);

  // Quick Restock Action
  const handleOpenRestockModal = (item, defaultQty = 25) => {
    setSelectedProductForRestock(item);
    setRestockAmount(String(defaultQty || 25));
    setRestockNotes(item.reason ? `Fulfilling recommendation: ${item.reason}` : 'Routine restocking');
    setIsRestockOpen(true);
  };

  const handleConfirmRestock = async (e) => {
    e.preventDefault();
    if (!selectedProductForRestock) return;
    const qty = parseInt(restockAmount, 10);
    if (!qty || qty <= 0) {
      toast.error('Please enter a valid replenishment quantity');
      return;
    }

    setConfirmingRestock(true);
    try {
      const res = await inventoryApi.confirmReplenishment({
        product_id: selectedProductForRestock.product_id,
        quantity: qty,
        warehouse: selectedProductForRestock.warehouse || 'Central Hub Warehouse',
        notes: restockNotes,
      });
      toast.success(res.message || `Replenished ${qty} units successfully!`);
      setIsRestockOpen(false);
      loadData(); // Refresh current tab data
    } catch {
      toast.error('Failed to process replenishment');
    } finally {
      setConfirmingRestock(false);
    }
  };

  // Distinct categories in inventory
  const categories = React.useMemo(() => {
    const set = new Set();
    inventoryList.forEach((i) => { if (i.category) set.add(i.category); });
    return ['All', ...Array.from(set)];
  }, [inventoryList]);

  // Quick Overview Stats
  const totalUnits = React.useMemo(() => inventoryList.reduce((acc, i) => acc + (i.current_stock || 0), 0), [inventoryList]);
  const outOfStockCount = React.useMemo(() => inventoryList.filter((i) => i.current_stock <= 0).length, [inventoryList]);
  const lowStockCount = React.useMemo(() => inventoryList.filter((i) => i.current_stock > 0 && i.is_low_stock).length, [inventoryList]);
  const inStockCount = React.useMemo(() => inventoryList.filter((i) => i.current_stock > i.reorder_level).length, [inventoryList]);

  return (
    <div className="space-y-6 pb-12">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-[#3B0A33] tracking-tight">
              Inventory Intelligence
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#E0F7F8] text-[#2BB8BF] border border-[#BCEEF1]">
              Live Tracking
            </span>
          </div>
          <p className="text-xs text-[#A98AA0] mt-0.5">
            Turnover analytics, multi-warehouse stock controls, and automated replenishment
          </p>
        </div>

        {/* Tab Switcher Pills */}
        <div className="flex items-center bg-[#F0FCFD] p-1 rounded-2xl border border-[#BCEEF1] shadow-xs">
          {[
            { id: 'inventory', label: 'Stock Levels', icon: Boxes },
            { id: 'replenishment', label: 'Replenishment', icon: PackageCheck },
            { id: 'alerts', label: 'Alerts', icon: AlertTriangle },
            { id: 'movements', label: 'Movements Audit', icon: History },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl text-xs font-semibold transition-all ${
                  active
                    ? 'bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-white shadow-xs'
                    : 'text-[#6B4A62] hover:text-[#3B0A33]'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {/* KPI Cards Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        <div className="p-3.5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[10px] uppercase font-bold text-[#A98AA0] tracking-wider">Total Units</span>
          <div className="text-xl font-bold text-[#3B0A33] mt-1">{totalUnits.toLocaleString()}</div>
          <p className="text-[10px] text-[#A98AA0]">Warehouse volume</p>
        </div>

        <div className="p-3.5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[10px] uppercase font-bold text-[#A98AA0] tracking-wider">Turnover Rate</span>
          <div className="text-xl font-bold text-[#2BB8BF] mt-1">
            {turnoverData?.turnover_rate !== undefined ? `${turnoverData.turnover_rate}x` : '—'}
          </div>
          <p className="text-[10px] text-[#A98AA0]">COGS / Avg Value</p>
        </div>

        <div className="p-3.5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[10px] uppercase font-bold text-[#A98AA0] tracking-wider">Inventory Value</span>
          <div className="text-xl font-bold text-[#3B0A33] mt-1">
            ₹{(turnoverData?.average_inventory_value || 0).toLocaleString()}
          </div>
          <p className="text-[10px] text-[#A98AA0]">Valued at cost price</p>
        </div>

        <div className="p-3.5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[10px] uppercase font-bold text-emerald-600 tracking-wider">In Stock</span>
          <div className="text-xl font-bold text-emerald-700 mt-1">{inStockCount}</div>
          <p className="text-[10px] text-[#A98AA0]">Healthy threshold</p>
        </div>

        <div className="p-3.5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[10px] uppercase font-bold text-amber-600 tracking-wider">Low Stock</span>
          <div className="text-xl font-bold text-amber-700 mt-1">{lowStockCount}</div>
          <p className="text-[10px] text-[#A98AA0]">≤ Reorder level</p>
        </div>

        <div className="p-3.5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[10px] uppercase font-bold text-rose-600 tracking-wider">Out of Stock</span>
          <div className="text-xl font-bold text-rose-700 mt-1">{outOfStockCount}</div>
          <p className="text-[10px] text-[#A98AA0]">Immediate action</p>
        </div>
      </div>

      {/* ======================================================== */}
      {/* TAB 1: INVENTORY STOCK OVERVIEW */}
      {/* ======================================================== */}
      {activeTab === 'inventory' && (
        <div className="space-y-4">
          {/* Filters Bar */}
          <div className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs flex flex-wrap items-center justify-between gap-3">
            {/* Search */}
            <div className="relative min-w-[220px]">
              <Search className="w-3.5 h-3.5 text-[#A98AA0] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search products, warehouses..."
                className="w-full pl-8 pr-3 py-1.5 text-xs bg-[#F0FCFD]/50 border border-[#BCEEF1] rounded-xl text-[#3B0A33] placeholder-[#A98AA0] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/30"
              />
            </div>

            {/* Dropdowns */}
            <div className="flex flex-wrap items-center gap-2.5">
              {/* Warehouse */}
              <select
                value={warehouseFilter}
                onChange={(e) => setWarehouseFilter(e.target.value)}
                className="text-xs bg-white border border-[#BCEEF1] text-[#3B0A33] rounded-xl px-2.5 py-1.5 focus:outline-none"
              >
                <option value="All">All Warehouses</option>
                {warehousesList.map((w) => (
                  <option key={w.warehouse_id} value={w.warehouse_name}>{w.warehouse_name}</option>
                ))}
              </select>

              {/* Category */}
              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="text-xs bg-white border border-[#BCEEF1] text-[#3B0A33] rounded-xl px-2.5 py-1.5 focus:outline-none"
              >
                {categories.map((c) => (
                  <option key={c} value={c}>{c === 'All' ? 'All Categories' : c}</option>
                ))}
              </select>

              {/* Vendor (Admin only) */}
              {!isVendor && (
                <select
                  value={selectedVendor}
                  onChange={(e) => setSelectedVendor(e.target.value)}
                  className="text-xs bg-white border border-[#BCEEF1] text-[#3B0A33] rounded-xl px-2.5 py-1.5 focus:outline-none"
                >
                  <option value="all">All Vendors</option>
                  {vendorsList.map((v) => (
                    <option key={v.vendor_id} value={v.vendor_id}>{v.business_name}</option>
                  ))}
                </select>
              )}

              {/* Low Stock Toggle */}
              <label className="flex items-center gap-1.5 text-xs text-[#6B4A62] cursor-pointer pl-1">
                <input
                  type="checkbox"
                  checked={lowStockOnly}
                  onChange={(e) => setLowStockOnly(e.target.checked)}
                  className="rounded text-[#2BB8BF] focus:ring-[#52DEE5]"
                />
                <span>Low stock only</span>
              </label>

              <button
                onClick={loadData}
                disabled={loading}
                className="p-1.5 rounded-xl border border-[#BCEEF1] hover:bg-[#F0FCFD] text-[#2BB8BF] transition-colors"
                title="Refresh"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              </button>
            </div>
          </div>

          {/* Table */}
          <div className="rounded-2xl bg-white border border-[#BCEEF1] shadow-xs overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-[#BCEEF1] bg-[#F0FCFD]/40 text-[11px] uppercase font-bold text-[#A98AA0]">
                    <th className="py-3 px-4">Product</th>
                    <th className="py-3 px-3">Category</th>
                    <th className="py-3 px-3">Vendor</th>
                    <th className="py-3 px-3">Warehouse</th>
                    <th className="py-3 px-3">Cost Price</th>
                    <th className="py-3 px-3">Retail Price</th>
                    <th className="py-3 px-3">Current Stock</th>
                    <th className="py-3 px-3">Reorder Threshold</th>
                    <th className="py-3 px-3">Status</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#BCEEF1]/50 text-[#6B4A62]">
                  {loading ? (
                    <tr>
                      <td colSpan={10} className="py-12 text-center text-[#A98AA0]">
                        Loading inventory intelligence...
                      </td>
                    </tr>
                  ) : inventoryList.length === 0 ? (
                    <tr>
                      <td colSpan={10} className="py-12">
                        <EmptyState title="No Inventory Matches" message="Try relaxing filters or search term." />
                      </td>
                    </tr>
                  ) : (
                    inventoryList.map((item) => {
                      const isOut = item.current_stock <= 0;
                      const isLow = !isOut && item.is_low_stock;
                      return (
                        <tr key={item.inventory_id} className="hover:bg-[#F0FCFD]/50 transition-colors">
                          <td className="py-3 px-4">
                            <div className="font-semibold text-[#3B0A33]">{item.product_name}</div>
                            <div className="text-[10px] text-[#A98AA0]">ID: #{item.product_id}</div>
                          </td>
                          <td className="py-3 px-3">{item.category}</td>
                          <td className="py-3 px-3">{item.vendor_name}</td>
                          <td className="py-3 px-3 text-[#A98AA0]">{item.warehouse}</td>
                          <td className="py-3 px-3 font-medium text-[#6B4A62]">₹{item.cost_price?.toLocaleString()}</td>
                          <td className="py-3 px-3 font-semibold text-[#3B0A33]">₹{item.price?.toLocaleString()}</td>
                          <td className="py-3 px-3 font-bold text-[#3B0A33]">
                            <span className={isOut ? 'text-rose-600' : (isLow ? 'text-amber-600' : 'text-emerald-600')}>
                              {item.current_stock} units
                            </span>
                          </td>
                          <td className="py-3 px-3 text-[#A98AA0]">{item.reorder_level} units</td>
                          <td className="py-3 px-3">
                            {isOut ? (
                              <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                                Out of Stock
                              </span>
                            ) : isLow ? (
                              <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-50 text-amber-700 border border-amber-200">
                                Low Stock
                              </span>
                            ) : (
                              <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                                In Stock
                              </span>
                            )}
                          </td>
                          <td className="py-3 px-4 text-right">
                            <button
                              onClick={() => handleOpenRestockModal(item, isOut ? 50 : 25)}
                              className="px-2.5 py-1 rounded-lg border border-[#BCEEF1] bg-white hover:bg-[#E0F7F8] text-[#2BB8BF] font-semibold text-[11px] transition-colors"
                            >
                              Restock
                            </button>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ======================================================== */}
      {/* TAB 2: REPLENISHMENT RECOMMENDATIONS */}
      {/* ======================================================== */}
      {activeTab === 'replenishment' && (
        <div className="space-y-4">
          <div className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-[#3B0A33]">
                Automated Replenishment Optimization
              </h2>
              <p className="text-xs text-[#A98AA0]">
                Suggested Reorder Quantity = Target Stock - Current Stock (based on lead time demand velocity)
              </p>
            </div>
            <button
              onClick={loadData}
              disabled={loading}
              className="p-2 rounded-xl border border-[#BCEEF1] text-[#2BB8BF] hover:bg-[#F0FCFD]"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {loading ? (
              <div className="col-span-3 text-center py-12 text-[#A98AA0]">Loading replenishment recommendations...</div>
            ) : replenishmentList.length === 0 ? (
              <div className="col-span-3">
                <EmptyState title="All Stock Healthy" message="No urgent replenishment orders recommended right now." />
              </div>
            ) : (
              replenishmentList.map((rec) => {
                const isHigh = rec.priority === 'High';
                const isMed = rec.priority === 'Medium';
                return (
                  <div
                    key={rec.product_id}
                    className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs flex flex-col justify-between space-y-3"
                  >
                    <div>
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="text-[10px] uppercase font-bold text-[#2BB8BF] tracking-wider">
                          {rec.category}
                        </span>
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                            isHigh
                              ? 'bg-rose-50 text-rose-700 border border-rose-200'
                              : isMed
                              ? 'bg-amber-50 text-amber-700 border border-amber-200'
                              : 'bg-[#E0F7F8] text-[#14363E] border border-[#BCEEF1]'
                          }`}
                        >
                          {rec.priority} Priority
                        </span>
                      </div>

                      <h3 className="text-sm font-bold text-[#3B0A33]">{rec.product_name}</h3>
                      <p className="text-xs text-[#A98AA0]">Vendor: {rec.vendor_name}</p>

                      <div className="mt-3 p-2.5 rounded-xl bg-[#F0FCFD] border border-[#BCEEF1] text-xs space-y-1">
                        <div className="flex justify-between">
                          <span className="text-[#A98AA0]">Current Stock:</span>
                          <span className="font-bold text-[#3B0A33]">{rec.current_stock} units</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-[#A98AA0]">Target Stock:</span>
                          <span className="font-semibold text-[#3B0A33]">{rec.target_stock} units</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-[#A98AA0]">Daily Demand:</span>
                          <span>~{rec.forecast_daily_demand} units/day</span>
                        </div>
                        <div className="flex justify-between pt-1 border-t border-[#BCEEF1]/60">
                          <span className="font-semibold text-[#2BB8BF]">Suggested Reorder:</span>
                          <span className="font-bold text-sm text-[#2BB8BF]">+{rec.suggested_quantity} units</span>
                        </div>
                      </div>

                      <p className="text-[11px] text-[#6B4A62] mt-2 italic leading-tight">
                        "{rec.reason}"
                      </p>
                    </div>

                    <button
                      onClick={() => handleOpenRestockModal(rec, rec.suggested_quantity)}
                      className="w-full py-2 px-3 rounded-xl bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-white text-xs font-semibold shadow-xs hover:shadow-md transition-all flex items-center justify-center gap-1.5"
                    >
                      <Check className="w-3.5 h-3.5" />
                      <span>Review & Confirm (+{rec.suggested_quantity})</span>
                    </button>
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}

      {/* ======================================================== */}
      {/* TAB 3: LOW-STOCK ALERTS */}
      {/* ======================================================== */}
      {activeTab === 'alerts' && (
        <div className="rounded-2xl bg-white border border-[#BCEEF1] shadow-xs overflow-hidden">
          <div className="p-4 border-b border-[#BCEEF1] flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-[#3B0A33]">Active Stock Shortage Alerts</h2>
              <p className="text-xs text-[#A98AA0]">Deduplicated warnings for items at or below safety reorder thresholds</p>
            </div>
            <button onClick={loadData} className="p-1.5 rounded-lg border border-[#BCEEF1] text-[#2BB8BF]">
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#BCEEF1] bg-[#F0FCFD]/40 text-[11px] uppercase font-bold text-[#A98AA0]">
                  <th className="py-3 px-4">Product Name</th>
                  <th className="py-3 px-3">Category</th>
                  <th className="py-3 px-3">Vendor</th>
                  <th className="py-3 px-3">Current Stock</th>
                  <th className="py-3 px-3">Reorder Threshold</th>
                  <th className="py-3 px-3">Shortage</th>
                  <th className="py-3 px-3">Status</th>
                  <th className="py-3 px-4">Recommended Action</th>
                  <th className="py-3 px-4 text-right">Quick Restock</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#BCEEF1]/50 text-[#6B4A62]">
                {alertsList.length === 0 ? (
                  <tr>
                    <td colSpan={9} className="py-12 text-center text-[#A98AA0]">
                      No low-stock alerts currently active. All inventory levels are adequate!
                    </td>
                  </tr>
                ) : (
                  alertsList.map((alert) => (
                    <tr key={alert.product_id} className="hover:bg-[#F0FCFD]/50 transition-colors">
                      <td className="py-3 px-4 font-semibold text-[#3B0A33]">{alert.product_name}</td>
                      <td className="py-3 px-3">{alert.category}</td>
                      <td className="py-3 px-3">{alert.vendor_name}</td>
                      <td className="py-3 px-3 font-bold text-rose-600">{alert.current_stock} units</td>
                      <td className="py-3 px-3">{alert.reorder_level} units</td>
                      <td className="py-3 px-3 font-semibold text-amber-700">+{alert.shortage} units</td>
                      <td className="py-3 px-3">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${alert.status === 'Out of Stock' ? 'bg-rose-50 text-rose-700 border border-rose-200' : 'bg-amber-50 text-amber-700 border border-amber-200'}`}>
                          {alert.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-xs text-[#3B0A33] font-medium">{alert.recommended_action}</td>
                      <td className="py-3 px-4 text-right">
                        <button
                          onClick={() => handleOpenRestockModal(alert, alert.shortage || 25)}
                          className="px-2.5 py-1 rounded-lg bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-white font-semibold text-[11px]"
                        >
                          Restock
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ======================================================== */}
      {/* TAB 4: INVENTORY MOVEMENTS AUDIT TRAIL */}
      {/* ======================================================== */}
      {activeTab === 'movements' && (
        <div className="rounded-2xl bg-white border border-[#BCEEF1] shadow-xs overflow-hidden">
          <div className="p-4 border-b border-[#BCEEF1] flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-[#3B0A33]">Chronological Movement Audit Trail</h2>
              <p className="text-xs text-[#A98AA0]">Full ledger of stock adjustments, sales decrements, cancellations, and restocks</p>
            </div>
            <button onClick={loadData} className="p-1.5 rounded-lg border border-[#BCEEF1] text-[#2BB8BF]">
              <RefreshCw className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#BCEEF1] bg-[#F0FCFD]/40 text-[11px] uppercase font-bold text-[#A98AA0]">
                  <th className="py-3 px-4">Timestamp</th>
                  <th className="py-3 px-3">Product</th>
                  <th className="py-3 px-3">Type</th>
                  <th className="py-3 px-3">Qty</th>
                  <th className="py-3 px-3">Stock Before → After</th>
                  <th className="py-3 px-3">Warehouse</th>
                  <th className="py-3 px-3">Reference ID</th>
                  <th className="py-3 px-4">Reason / Notes</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#BCEEF1]/50 text-[#6B4A62]">
                {movementsList.length === 0 ? (
                  <tr>
                    <td colSpan={8} className="py-12 text-center text-[#A98AA0]">
                      No movement history recorded yet.
                    </td>
                  </tr>
                ) : (
                  movementsList.map((m) => {
                    const isSale = m.movement_type === 'sale';
                    const isRestock = m.movement_type === 'restock';
                    const isCancel = m.movement_type === 'cancel';
                    return (
                      <tr key={m.movement_id} className="hover:bg-[#F0FCFD]/50 transition-colors">
                        <td className="py-3 px-4 text-[#A98AA0]">
                          {new Date(m.timestamp).toLocaleString()}
                        </td>
                        <td className="py-3 px-3 font-semibold text-[#3B0A33]">{m.product_name}</td>
                        <td className="py-3 px-3">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                              isSale
                                ? 'bg-[#E0F7F8] text-[#0F2C33] border border-[#BCEEF1]'
                                : isRestock
                                ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                                : isCancel
                                ? 'bg-amber-50 text-amber-800 border border-amber-200'
                                : 'bg-slate-50 text-slate-800 border border-slate-200'
                            }`}
                          >
                            {m.movement_type}
                          </span>
                        </td>
                        <td className="py-3 px-3 font-bold">
                          {isSale ? `-${m.quantity}` : `+${m.quantity}`}
                        </td>
                        <td className="py-3 px-3 text-[#3B0A33]">
                          {m.previous_stock !== null ? m.previous_stock : '—'} → <span className="font-bold">{m.new_stock !== null ? m.new_stock : '—'}</span>
                        </td>
                        <td className="py-3 px-3 text-[#A98AA0]">{m.warehouse}</td>
                        <td className="py-3 px-3 font-mono text-[10px] text-[#A98AA0]">{m.reference_id || '—'}</td>
                        <td className="py-3 px-4 text-xs">{m.reason || '—'}</td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Restock Confirmation Modal */}
      {isRestockOpen && selectedProductForRestock && (
        <Modal
          isOpen={isRestockOpen}
          onClose={() => setIsRestockOpen(false)}
          title={`Confirm Replenishment: ${selectedProductForRestock.product_name}`}
        >
          <form onSubmit={handleConfirmRestock} className="space-y-4">
            <div className="p-3 rounded-xl bg-[#F0FCFD] border border-[#BCEEF1] text-xs text-[#6B4A62] space-y-1">
              <div className="flex justify-between">
                <span>Current Stock:</span>
                <span className="font-bold text-[#3B0A33]">{selectedProductForRestock.current_stock} units</span>
              </div>
              <div className="flex justify-between">
                <span>Warehouse Location:</span>
                <span className="font-semibold text-[#3B0A33]">{selectedProductForRestock.warehouse || 'Central Hub Warehouse'}</span>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#6B4A62] mb-1">
                Replenishment Quantity (Units to Add)
              </label>
              <input
                type="number"
                min="1"
                required
                value={restockAmount}
                onChange={(e) => setRestockAmount(e.target.value)}
                className="w-full px-3 py-2 text-xs bg-white border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/30"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#6B4A62] mb-1">
                Order Notes / Purchase Reference
              </label>
              <input
                type="text"
                value={restockNotes}
                onChange={(e) => setRestockNotes(e.target.value)}
                placeholder="e.g. Supplier PO #88412"
                className="w-full px-3 py-2 text-xs bg-white border border-[#BCEEF1] rounded-xl text-[#3B0A33] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/30"
              />
            </div>

            <div className="flex items-center justify-end gap-2.5 pt-2">
              <button
                type="button"
                onClick={() => setIsRestockOpen(false)}
                className="px-4 py-2 rounded-xl border border-[#BCEEF1] text-xs font-semibold text-[#6B4A62] hover:bg-slate-50 transition-colors"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={confirmingRestock}
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-white text-xs font-semibold shadow-xs hover:shadow-md transition-all disabled:opacity-50"
              >
                {confirmingRestock ? 'Processing...' : 'Confirm Stock Intake'}
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}
