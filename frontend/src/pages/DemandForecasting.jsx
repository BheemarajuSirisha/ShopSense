import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { 
  LineChart as LineChartIcon, 
  Download, 
  Filter, 
  TrendingUp, 
  Calendar, 
  CheckCircle2, 
  AlertCircle, 
  RefreshCw,
  Info,
  Package
} from 'lucide-react';
import { 
  ResponsiveContainer, 
  ComposedChart, 
  Line, 
  Area, 
  XAxis, 
  YAxis, 
  Tooltip, 
  CartesianGrid, 
  Legend 
} from 'recharts';
import toast from 'react-hot-toast';
import { inventoryApi, productsApi, vendorsApi } from '../api';
import { useAuth } from '../context/useAuth';
import EmptyState from '../components/EmptyState';

export default function DemandForecasting() {
  const { user } = useAuth();
  const isVendor = user?.tokenRole === 'vendor' || user?.role?.toLowerCase().includes('merchant') || user?.role?.toLowerCase().includes('vendor');

  const [horizonDays, setHorizonDays] = useState(30);
  const [selectedProduct, setSelectedProduct] = useState('all');
  const [selectedVendor, setSelectedVendor] = useState(isVendor ? String(user?.vendor_id || 1) : 'all');

  const [productsList, setProductsList] = useState([]);
  const [vendorsList, setVendorsList] = useState([]);

  const [forecastData, setForecastData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);

  // Load dropdown options
  useEffect(() => {
    const fetchOptions = async () => {
      try {
        const prods = await productsApi.getAll(isVendor ? { vendor_id: user?.vendor_id || 1 } : {});
        setProductsList(prods || []);

        if (!isVendor) {
          const vends = await vendorsApi.getAll();
          setVendorsList(vends || []);
        }
      } catch (err) {
        console.error('Failed to load filter options:', err);
      }
    };
    fetchOptions();
  }, [isVendor, user]);

  // Load Forecast data
  const loadForecast = async () => {
    setLoading(true);
    try {
      const params = { horizon_days: horizonDays };
      if (selectedProduct !== 'all') params.product_id = parseInt(selectedProduct, 10);
      if (selectedVendor !== 'all') params.vendor_id = parseInt(selectedVendor, 10);

      const res = await inventoryApi.getForecast(params);
      setForecastData(res);
    } catch (err) {
      toast.error('Failed to compute demand forecast');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadForecast();
  }, [horizonDays, selectedProduct, selectedVendor]);

  // Handle CSV Download
  const handleDownloadCsv = async () => {
    setDownloading(true);
    try {
      const params = { horizon_days: horizonDays };
      if (selectedProduct !== 'all') params.product_id = parseInt(selectedProduct, 10);
      if (selectedVendor !== 'all') params.vendor_id = parseInt(selectedVendor, 10);

      const blobData = await inventoryApi.downloadForecastCsv(params);
      const url = window.URL.createObjectURL(new Blob([blobData], { type: 'text/csv' }));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `shopsense_demand_forecast_${horizonDays}d.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      toast.success('Forecast CSV downloaded successfully');
    } catch {
      toast.error('Failed to download forecast CSV');
    } finally {
      setDownloading(false);
    }
  };

  // Combine historical and future forecast points for the chart
  const chartData = React.useMemo(() => {
    if (!forecastData) return [];
    const points = [];

    // Historical points
    (forecastData.historical || []).forEach((pt) => {
      points.push({
        date: pt.date.slice(5), // MM-DD
        fullDate: pt.date,
        Actual: pt.actual,
        Predicted: pt.predicted,
        Forecast: null,
        isFuture: false,
      });
    });

    // Future points
    (forecastData.forecast || []).forEach((pt) => {
      points.push({
        date: pt.date.slice(5),
        fullDate: pt.date,
        Actual: null,
        Predicted: null,
        Forecast: pt.predicted_demand,
        LowerCI: pt.lower_bound,
        UpperCI: pt.upper_bound,
        isFuture: true,
      });
    });

    return points;
  }, [forecastData]);

  const metrics = forecastData?.metrics || {};
  const summary = forecastData?.summary || {};

  return (
    <div className="space-y-6 pb-12">
      {/* Top Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-[#3B0A33] tracking-tight">
              Demand Forecasting Engine
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#E0F7F8] text-[#2BB8BF] border border-[#BCEEF1]">
              ML Powered
            </span>
          </div>
          <p className="text-xs text-[#A98AA0] mt-0.5">
            Random Forest model with rolling lags and chronological train/test validation
          </p>
        </div>

        {/* Action buttons */}
        <div className="flex items-center gap-2.5">
          <button
            onClick={loadForecast}
            disabled={loading}
            className="p-2.5 rounded-xl border border-[#BCEEF1] bg-white hover:bg-[#F0FCFD] text-[#2BB8BF] transition-colors shadow-xs"
            title="Refresh Forecast"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
          <button
            onClick={handleDownloadCsv}
            disabled={downloading || loading}
            className="flex items-center gap-2 px-3.5 py-2.5 rounded-xl bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-white text-xs font-semibold shadow-xs hover:shadow-md transition-all disabled:opacity-50"
          >
            <Download className="w-4 h-4" />
            <span>{downloading ? 'Exporting...' : 'Download CSV'}</span>
          </button>
        </div>
      </div>

      {/* Control Filter Bar */}
      <div className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs flex flex-wrap items-center justify-between gap-4">
        {/* Horizon Selector */}
        <div className="flex items-center gap-2">
          <Calendar className="w-4 h-4 text-[#52DEE5]" />
          <span className="text-xs font-semibold text-[#6B4A62]">Forecast Horizon:</span>
          <div className="flex items-center bg-[#F0FCFD] p-1 rounded-xl border border-[#BCEEF1]">
            {[7, 30, 90].map((h) => (
              <button
                key={h}
                onClick={() => setHorizonDays(h)}
                className={`px-3 py-1 rounded-lg text-xs font-semibold transition-all ${
                  horizonDays === h
                    ? 'bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-white shadow-xs'
                    : 'text-[#6B4A62] hover:text-[#3B0A33]'
                }`}
              >
                {h} Days
              </button>
            ))}
          </div>
        </div>

        {/* Dropdowns */}
        <div className="flex flex-wrap items-center gap-3">
          {/* Product Filter */}
          <div className="flex items-center gap-1.5">
            <Package className="w-3.5 h-3.5 text-[#52DEE5]" />
            <select
              value={selectedProduct}
              onChange={(e) => setSelectedProduct(e.target.value)}
              className="text-xs bg-white border border-[#BCEEF1] text-[#3B0A33] rounded-xl px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/30"
            >
              <option value="all">All Products (Marketplace)</option>
              {productsList.map((p) => (
                <option key={p.product_id} value={p.product_id}>
                  {p.product_name}
                </option>
              ))}
            </select>
          </div>

          {/* Vendor Filter (Admin only) */}
          {!isVendor && (
            <div className="flex items-center gap-1.5">
              <Filter className="w-3.5 h-3.5 text-[#52DEE5]" />
              <select
                value={selectedVendor}
                onChange={(e) => setSelectedVendor(e.target.value)}
                className="text-xs bg-white border border-[#BCEEF1] text-[#3B0A33] rounded-xl px-3 py-1.5 focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/30"
              >
                <option value="all">All Vendors</option>
                {vendorsList.map((v) => (
                  <option key={v.vendor_id} value={v.vendor_id}>
                    {v.business_name}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
      </div>

      {/* KPI Evaluation Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Accuracy Metric */}
        <div className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs relative overflow-hidden">
          <div className="flex items-center justify-between">
            <span className="text-[11px] uppercase font-bold tracking-wider text-[#A98AA0]">Model Accuracy (100-WAPE)</span>
            {metrics.target_met ? (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-50 border border-emerald-200 text-emerald-700">
                <CheckCircle2 className="w-3 h-3" /> Target Met (≥80%)
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-50 border border-amber-200 text-amber-700">
                <AlertCircle className="w-3 h-3" /> Target Not Met
              </span>
            )}
          </div>
          <div className="mt-2 text-2xl font-bold text-[#3B0A33]">
            {loading ? '...' : `${metrics.accuracy_pct || 0}%`}
          </div>
          <p className="text-[11px] text-[#A98AA0] mt-1">
            Measured on {metrics.held_out_days || 0} held-out validation days
          </p>
        </div>

        {/* MAE */}
        <div className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[11px] uppercase font-bold tracking-wider text-[#A98AA0]">Mean Absolute Error (MAE)</span>
          <div className="mt-2 text-2xl font-bold text-[#3B0A33]">
            {loading ? '...' : `${metrics.mae || 0} units`}
          </div>
          <p className="text-[11px] text-[#A98AA0] mt-1">
            Average absolute unit deviation per day
          </p>
        </div>

        {/* RMSE */}
        <div className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[11px] uppercase font-bold tracking-wider text-[#A98AA0]">Root Mean Squared Error</span>
          <div className="mt-2 text-2xl font-bold text-[#3B0A33]">
            {loading ? '...' : `${metrics.rmse || 0} units`}
          </div>
          <p className="text-[11px] text-[#A98AA0] mt-1">
            Penalizes large outlier forecast errors
          </p>
        </div>

        {/* Projected Demand */}
        <div className="p-4 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs">
          <span className="text-[11px] uppercase font-bold tracking-wider text-[#A98AA0]">Projected Demand ({horizonDays}d)</span>
          <div className="mt-2 text-2xl font-bold text-[#2BB8BF]">
            {loading ? '...' : `${summary.total_forecasted_units || 0} units`}
          </div>
          <p className="text-[11px] text-[#A98AA0] mt-1">
            ~{summary.daily_average_forecast || 0} units/day expected
          </p>
        </div>
      </div>

      {/* Methodology Explanation Banner */}
      {metrics.explanation && (
        <div className="p-4 rounded-2xl bg-[#F0FCFD] border border-[#BCEEF1] flex items-start gap-3 text-xs text-[#6B4A62]">
          <Info className="w-5 h-5 text-[#52DEE5] shrink-0 mt-0.5" />
          <div className="space-y-1">
            <p className="font-semibold text-[#3B0A33]">Methodology & Validation Note:</p>
            <p>{metrics.explanation}</p>
          </div>
        </div>
      )}

      {/* Actual vs Forecast Chart */}
      <div className="p-5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h2 className="text-sm font-bold text-[#3B0A33]">
              Actual vs Predicted Historical Demand & Forward Forecast
            </h2>
            <p className="text-xs text-[#A98AA0]">
              Historical timeline (recent actuals) followed by {horizonDays}-day forward projected demand curve
            </p>
          </div>
          <div className="flex items-center gap-4 text-xs font-medium text-[#6B4A62]">
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-[#2BB8BF]" /> Actual
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-[#A98AA0]" /> In-Sample / Test Fit
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-3 h-3 rounded-full bg-[#52DEE5]" /> {horizonDays}d Forecast
            </span>
          </div>
        </div>

        <div className="h-80 w-full">
          {loading ? (
            <div className="h-full flex items-center justify-center text-xs text-[#A98AA0]">
              Loading forecast model...
            </div>
          ) : chartData.length === 0 ? (
            <EmptyState title="No Forecast Available" message="Insufficient historical data to render chart." />
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={chartData} margin={{ top: 10, right: 20, left: 0, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E0F7F8" />
                <XAxis dataKey="date" tick={{ fontSize: 10, fill: '#6B4A62' }} interval="preserveStartEnd" />
                <YAxis tick={{ fontSize: 10, fill: '#6B4A62' }} domain={[0, 'auto']} />
                <Tooltip
                  content={({ active, payload, label }) => {
                    if (active && payload && payload.length) {
                      const dataPoint = payload[0].payload;
                      return (
                        <div className="bg-[#0F2C33] text-white p-3 rounded-xl border border-[#BCEEF1] text-xs shadow-xl space-y-1">
                          <p className="font-bold text-[#52DEE5]">{dataPoint.fullDate}</p>
                          {dataPoint.Actual !== null && (
                            <p className="text-white">Actual Demand: <span className="font-bold">{dataPoint.Actual} units</span></p>
                          )}
                          {dataPoint.Predicted !== null && (
                            <p className="text-white/80">Predicted: <span className="font-bold">{dataPoint.Predicted} units</span></p>
                          )}
                          {dataPoint.Forecast !== null && (
                            <>
                              <p className="text-[#52DEE5]">Future Forecast: <span className="font-bold text-white">{dataPoint.Forecast} units</span></p>
                              <p className="text-[10px] text-white/60">80% CI: {dataPoint.LowerCI} - {dataPoint.UpperCI} units</p>
                            </>
                          )}
                        </div>
                      );
                    }
                    return null;
                  }}
                />
                {/* Historical Actuals */}
                <Line type="monotone" dataKey="Actual" stroke="#2BB8BF" strokeWidth={2.5} dot={false} />
                {/* Model Predictions on test window */}
                <Line type="monotone" dataKey="Predicted" stroke="#A98AA0" strokeDasharray="3 3" strokeWidth={1.5} dot={false} />
                {/* Forward Forecast */}
                <Line type="monotone" dataKey="Forecast" stroke="#52DEE5" strokeWidth={2.5} dot={{ r: 2, fill: '#52DEE5' }} />
                <Area type="monotone" dataKey="Forecast" fill="#52DEE5" fillOpacity={0.15} stroke="none" />
              </ComposedChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Detailed Forecast Timeline Table */}
      <div className="p-5 rounded-2xl bg-white border border-[#BCEEF1] shadow-xs space-y-3">
        <h3 className="text-sm font-bold text-[#3B0A33]">
          Projected Daily Demand Horizon ({horizonDays} Days)
        </h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#BCEEF1] text-[11px] uppercase font-bold text-[#A98AA0]">
                <th className="py-2.5 px-3">Date</th>
                <th className="py-2.5 px-3">Projected Demand</th>
                <th className="py-2.5 px-3">80% Confidence Interval</th>
                <th className="py-2.5 px-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#BCEEF1]/50 text-[#6B4A62]">
              {(forecastData?.forecast || []).slice(0, 15).map((row, idx) => (
                <tr key={idx} className="hover:bg-[#F0FCFD]/50 transition-colors">
                  <td className="py-2.5 px-3 font-semibold text-[#3B0A33]">{row.date}</td>
                  <td className="py-2.5 px-3 font-bold text-[#2BB8BF]">{row.predicted_demand} units</td>
                  <td className="py-2.5 px-3 text-[#A98AA0]">
                    [{row.lower_bound} – {row.upper_bound} units]
                  </td>
                  <td className="py-2.5 px-3">
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-[#E0F7F8] text-[#2BB8BF]">
                      Forecasted
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {(forecastData?.forecast || []).length > 15 && (
            <p className="text-[11px] text-center text-[#A98AA0] pt-3">
              Showing first 15 of {horizonDays} forecasted days. Download full CSV for all days.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
