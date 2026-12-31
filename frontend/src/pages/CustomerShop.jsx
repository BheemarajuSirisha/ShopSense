import React, { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Sparkles, 
  ShoppingBag, 
  ShoppingCart, 
  Search, 
  Store, 
  Check, 
  Plus, 
  Minus, 
  Trash2, 
  Eye, 
  Package, 
  ArrowRight, 
  CheckCircle2, 
  X, 
  Clock, 
  ShieldCheck,
  Tag
} from 'lucide-react';
import toast from 'react-hot-toast';
import { useAuth } from '../context/useAuth';
import { recommendationsApi, productsApi, transactionsApi } from '../api';
import { formatINR } from '../utils/formatters';
import { getProductImage, FALLBACK_PRODUCT_SVG } from '../utils/productImages';
import Badge from '../components/Badge';

const CATEGORIES = [
  'All',
  'Jewelry & Luxury',
  'Fragrance & Care',
  'Fashion & Apparel',
  'Home & Living',
  'Beauty & Wellness',
  'Accessories',
  'Consumer Electronics',
  'Gourmet & Beverage',
];

// Aesthetic Category Gradient Mapping
const CATEGORY_GRADIENTS = {
  'Jewelry & Luxury': 'from-amber-400/20 via-yellow-500/10 to-amber-600/20 text-amber-700',
  'Fragrance & Care': 'from-rose-400/20 via-pink-500/10 to-purple-500/20 text-rose-700',
  'Fashion & Apparel': 'from-violet-400/20 via-purple-500/10 to-indigo-500/20 text-purple-700',
  'Home & Living': 'from-emerald-400/20 via-teal-500/10 to-cyan-500/20 text-teal-700',
  'Beauty & Wellness': 'from-fuchsia-400/20 via-pink-400/10 to-rose-400/20 text-pink-700',
  'Accessories': 'from-cyan-400/20 via-teal-400/10 to-blue-400/20 text-cyan-800',
  'Consumer Electronics': 'from-blue-400/20 via-indigo-500/10 to-cyan-500/20 text-blue-700',
  'Gourmet & Beverage': 'from-orange-400/20 via-amber-500/10 to-yellow-500/20 text-amber-800',
};

export default function CustomerShop() {
  const { user } = useAuth();
  const [recommendations, setRecommendations] = useState([]);
  const [allProducts, setAllProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [recsLoading, setRecsLoading] = useState(true);

  // Filters
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');

  // Cart State
  const [cart, setCart] = useState([]);
  const [isCartOpen, setIsCartOpen] = useState(false);
  const [isCheckingOut, setIsCheckingOut] = useState(false);

  // Product Quick-View Modal
  const [selectedProduct, setSelectedProduct] = useState(null);

  useEffect(() => {
    loadData();
  }, [user]);

  const loadData = async () => {
    setRecsLoading(true);
    setLoading(true);

    try {
      // 1. Fetch Recommendations for this authenticated customer
      const recsPromise = recommendationsApi.get({
        customer_id: user?.customer_id || 44,
        limit: 6,
      }).catch(() => []);
      // 2. Fetch Catalog Products
      const prodsPromise = productsApi.getAll({ limit: 60 }).catch(() => []);

      const [recs, prods] = await Promise.all([recsPromise, prodsPromise]);
      setRecommendations(Array.isArray(recs) ? recs : []);
      setAllProducts(Array.isArray(prods) ? prods : []);
    } catch (err) {
      console.error('Failed to load shop items:', err);
    } finally {
      setRecsLoading(false);
      setLoading(false);
    }
  };

  // Add to Cart with ML Click Tracking
  const handleAddToCart = async (product, isRecommended = false) => {
    const availableStock = Number(product.current_stock ?? product.stock ?? 25);
    const existingItem = cart.find((item) => item.product_id === product.product_id);
    if (availableStock <= 0) {
      toast.error(`"${product.product_name}" is currently out of stock.`);
      return;
    }
    if (existingItem && existingItem.quantity >= availableStock) {
      toast.error(`Only ${availableStock} units available in stock.`);
      return;
    }

    // ML Click tracking for empirical CTR computation
    try {
      await recommendationsApi.trackInteraction({
        product_id: product.product_id,
        interaction_type: isRecommended ? 'recommendation_click' : 'add_to_cart'
      });
    } catch {
      // Non-blocking interaction logging
    }

    setCart((prevCart) => {
      const existing = prevCart.find((item) => item.product_id === product.product_id);
      if (existing) {
        return prevCart.map((item) =>
          item.product_id === product.product_id
            ? { ...item, quantity: item.quantity + 1 }
            : item
        );
      }
      return [...prevCart, { ...product, quantity: 1 }];
    });

    toast.success(`Added "${product.product_name}" to your cart!`, {
      icon: '🛍️',
      style: {
        borderRadius: '12px',
        background: '#0F2C33',
        color: '#fff',
      },
    });
  };

  // View Product Modal with View ML Tracking
  const handleViewProduct = async (product) => {
    setSelectedProduct(product);
    try {
      await recommendationsApi.trackInteraction({
        product_id: product.product_id,
        interaction_type: 'view'
      });
    } catch {
      // Silent
    }
  };

  const updateCartQuantity = (productId, delta) => {
    setCart((prev) =>
      prev
        .map((item) => {
          if (item.product_id === productId) {
            const newQty = item.quantity + delta;
            return newQty > 0 ? { ...item, quantity: newQty } : null;
          }
          return item;
        })
        .filter(Boolean)
    );
  };

  const removeFromCart = (productId) => {
    setCart((prev) => prev.filter((item) => item.product_id !== productId));
    toast('Item removed from cart', { icon: '🗑️' });
  };

  const cartTotal = cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
  const cartItemCount = cart.reduce((sum, item) => sum + item.quantity, 0);

  // Complete Checkout Order
  const handleCheckout = async () => {
    if (cart.length === 0) return;
    setIsCheckingOut(true);

    try {
      // Record transaction for each item in ledger
      for (const item of cart) {
        await transactionsApi.create({
          product_id: item.product_id,
          vendor_id: item.vendor_id,
          customer_id: user?.customer_id || 44,
          quantity: item.quantity,
          amount: Number((item.price * item.quantity).toFixed(2)),
        });

        // Also track purchase interaction
        await recommendationsApi.trackInteraction({
          product_id: item.product_id,
          interaction_type: 'purchase'
        }).catch(() => {});
      }

      toast.success('Order placed successfully! Warehouse inventory synchronized.', {
        duration: 4000,
        icon: '🎉',
        style: {
          borderRadius: '12px',
          background: '#0F2C33',
          color: '#52DEE5',
        },
      });

      setCart([]);
      setIsCartOpen(false);
      // Reload products to reflect decremented stock
      loadData();
    } catch (err) {
      const detail = err.response?.data?.detail;
      const msg = (typeof detail === 'string' ? detail : detail?.message) || err.message || 'Checkout failed. Please try again.';
      toast.error(msg);
    } finally {
      setIsCheckingOut(false);
    }
  };

  // Filter Catalog
  const filteredProducts = allProducts.filter((p) => {
    const matchesCategory = selectedCategory === 'All' || p.category === selectedCategory;
    const matchesSearch = !searchQuery.trim() ||
      p.product_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.category.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  return (
    <div className="space-y-8 pb-16">
      {/* Hero Welcome Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-[#0F2C33] via-[#14363E] to-[#183C45] p-6 sm:p-8 text-white shadow-xl">
        <div className="absolute right-0 top-0 bottom-0 w-1/2 opacity-10 pointer-events-none">
          <div className="w-full h-full bg-[radial-gradient(#52DEE5_1px,transparent_1px)] [background-size:16px_16px]" />
        </div>

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="max-w-xl space-y-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 backdrop-blur-xs text-[#52DEE5] text-xs font-semibold">
              <Sparkles className="w-3.5 h-3.5" />
              <span>Personalized AI Shopping Experience</span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
              Namaste, {user?.name || 'Shopper'}!
            </h1>
            <p className="text-xs sm:text-sm text-cyan-100/80 leading-relaxed">
              Explore your personalized recommendation feed generated from collaborative taste profiling, 
              and browse our verified marketplace catalog.
            </p>
          </div>

          {/* Cart Button with Counter */}
          <div className="flex items-center gap-3">
            <button
              onClick={() => setIsCartOpen(true)}
              className="relative inline-flex items-center gap-3 px-5 py-3 rounded-2xl bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-white font-bold text-sm shadow-lg hover:shadow-cyan-400/20 active:scale-95 transition-all"
            >
              <ShoppingCart className="w-5 h-5 text-white" />
              <span>My Shopping Cart</span>
              {cartItemCount > 0 && (
                <span className="w-6 h-6 rounded-full bg-[#0F2C33] text-white text-xs font-bold flex items-center justify-center animate-bounce">
                  {cartItemCount}
                </span>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* SECTION 1: RECOMMENDED FOR YOU (PHASE 4 REQUIREMENT) */}
      <section className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-[#52DEE5] to-[#2BB8BF] flex items-center justify-center text-white shadow-xs">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <div>
              <h2 className="text-xl font-bold font-heading text-[#3B0A33] tracking-tight">
                Recommended For You
              </h2>
              <p className="text-xs text-[#6B4A62]">
                Personalized selections powered by Item-Based Collaborative Filtering (Cosine Similarity)
              </p>
            </div>
          </div>

          <span className="self-start sm:self-auto px-3 py-1 rounded-full text-[11px] font-bold bg-[#E0F7F8] text-[#2BB8BF] border border-[#BCEEF1]">
            High Relevance Match (Top 5)
          </span>
        </div>

        {recsLoading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {[1, 2, 3].map((n) => (
              <div key={n} className="h-64 rounded-2xl bg-white border border-[#BCEEF1] skeleton-shimmer p-4" />
            ))}
          </div>
        ) : recommendations.length === 0 ? (
          <div className="p-8 rounded-2xl bg-white border border-[#BCEEF1] text-center space-y-2">
            <Sparkles className="w-8 h-8 text-[#52DEE5] mx-auto opacity-60" />
            <h3 className="text-sm font-bold text-[#3B0A33]">No recommendations generated yet</h3>
            <p className="text-xs text-[#A98AA0]">
              Interact with catalog items to begin training your personalized recommendation profile.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
            {recommendations.map((item, idx) => {
              const bgGradient = CATEGORY_GRADIENTS[item.category] || 'from-cyan-400/20 to-teal-500/20 text-teal-800';
              const isInCart = cart.some((c) => c.product_id === item.product_id);

              return (
                <motion.div
                  key={item.product_id}
                  initial={{ opacity: 0, y: 15 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: idx * 0.08 }}
                  className="plum-card group relative flex flex-col justify-between bg-white rounded-2xl border border-[#BCEEF1] shadow-[0_8px_24px_rgba(82,222,229,0.08)] hover:shadow-[0_14px_30px_rgba(82,222,229,0.18)] hover:-translate-y-1 transition-all p-5"
                >
                  {/* Top Header Card Info */}
                  <div>
                    {/* Product Image */}
                    <div className="w-full h-36 rounded-xl border border-[#BCEEF1]/60 relative overflow-hidden mb-3 bg-[#F0FCFD]">
                      <img
                        src={getProductImage(item)}
                        alt={item.product_name}
                        onError={(e) => {
                          e.currentTarget.onerror = null;
                          e.currentTarget.src = FALLBACK_PRODUCT_SVG;
                        }}
                        className="w-full h-full object-cover group-hover:scale-110 transition-transform duration-300"
                      />
                      {item.score && (
                        <span className="absolute top-2 right-2 px-2 py-0.5 rounded-full bg-white/90 backdrop-blur-xs text-[10px] font-bold text-[#0F2C33] shadow-xs">
                          {Math.round(item.score * 100)}% Match
                        </span>
                      )}
                    </div>

                    {/* Recommendation Reason Pill */}
                    <div className="mb-2.5">
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-[#F0FCFD] border border-[#BCEEF1] text-[11px] font-medium text-[#2BB8BF] leading-tight">
                        <Sparkles className="w-3 h-3 shrink-0 text-[#52DEE5]" />
                        <span className="line-clamp-1">{item.recommendation_reason || 'Personalized for your taste'}</span>
                      </span>
                    </div>

                    <h3 className="font-heading font-bold text-base text-[#3B0A33] group-hover:text-[#2BB8BF] transition-colors line-clamp-1">
                      {item.product_name}
                    </h3>

                    <div className="flex items-center gap-1.5 text-xs text-[#6B4A62] mt-1">
                      <Store className="w-3.5 h-3.5 text-[#52DEE5]" />
                      <span className="truncate">{item.vendor_name || `Vendor #${item.vendor_id}`}</span>
                    </div>
                  </div>

                  {/* Price & Actions */}
                  <div className="pt-4 mt-3 border-t border-[#BCEEF1]/60 space-y-3">
                    <div className="flex items-center justify-between">
                      <div>
                        <span className="text-xs text-[#A98AA0] block font-medium">Price</span>
                        <span className="text-lg font-bold text-[#52DEE5]">
                          {formatINR(item.price)}
                        </span>
                      </div>
                      <div className="text-right">
                        <span className="text-[10px] text-[#A98AA0] block font-medium">Stock Status</span>
                        <span className="inline-block text-xs font-semibold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-md border border-emerald-200">
                          In Stock ({item.current_stock || 25})
                        </span>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-2">
                      <button
                        onClick={() => handleViewProduct(item)}
                        className="w-full inline-flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl border border-[#BCEEF1] bg-[#F0FCFD] hover:bg-[#E0F7F8] text-[#2BB8BF] text-xs font-semibold transition-all active:scale-95"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        <span>View Details</span>
                      </button>

                      <button
                        onClick={() => handleAddToCart(item, true)}
                        className={`w-full inline-flex items-center justify-center gap-1.5 py-2 px-3 rounded-xl text-xs font-semibold transition-all shadow-xs active:scale-95 ${
                          isInCart
                            ? 'bg-emerald-600 text-white'
                            : 'bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-white hover:shadow-cyan-400/20'
                        }`}
                      >
                        {isInCart ? (
                          <>
                            <Check className="w-3.5 h-3.5" />
                            <span>In Cart</span>
                          </>
                        ) : (
                          <>
                            <ShoppingCart className="w-3.5 h-3.5" />
                            <span>Add to Cart</span>
                          </>
                        )}
                      </button>
                    </div>
                  </div>
                </motion.div>
              );
            })}
          </div>
        )}
      </section>

      {/* SECTION 2: EXPLORE MARKETPLACE CATALOG */}
      <section className="space-y-4 pt-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-bold font-heading text-[#3B0A33] tracking-tight">
              Marketplace Catalog
            </h2>
            <p className="text-xs text-[#6B4A62]">
              Browse verified merchant products with live inventory availability
            </p>
          </div>

          {/* Search Box */}
          <div className="relative w-full sm:w-72">
            <Search className="w-4 h-4 text-[#A98AA0] absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search products or category..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-white border border-[#BCEEF1] rounded-xl text-xs text-[#3B0A33] placeholder-[#A98AA0] focus:outline-none focus:ring-2 focus:ring-[#52DEE5]/20 focus:border-[#52DEE5] shadow-2xs"
            />
          </div>
        </div>

        {/* Category Pills */}
        <div className="flex items-center gap-2 overflow-x-auto pb-2 scrollbar-none">
          {CATEGORIES.map((cat) => {
            const isSelected = selectedCategory === cat;
            return (
              <button
                key={cat}
                onClick={() => setSelectedCategory(cat)}
                className={`px-3.5 py-1.5 rounded-full text-xs font-semibold whitespace-nowrap transition-all ${
                  isSelected
                    ? 'bg-[#0F2C33] text-[#52DEE5] shadow-xs'
                    : 'bg-white border border-[#BCEEF1] text-[#6B4A62] hover:bg-[#F0FCFD]'
                }`}
              >
                {cat}
              </button>
            );
          })}
        </div>

        {/* Products Grid */}
        {loading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {[1, 2, 3, 4].map((n) => (
              <div key={n} className="h-60 rounded-2xl bg-white border border-[#BCEEF1] skeleton-shimmer p-4" />
            ))}
          </div>
        ) : filteredProducts.length === 0 ? (
          <div className="p-12 rounded-2xl bg-white border border-[#BCEEF1] text-center space-y-2">
            <Package className="w-8 h-8 text-[#A98AA0] mx-auto" />
            <h3 className="text-sm font-bold text-[#3B0A33]">No products found</h3>
            <p className="text-xs text-[#A98AA0]">
              No active products match your current search query or category filter.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {filteredProducts.map((p) => {
              const bgGradient = CATEGORY_GRADIENTS[p.category] || 'from-cyan-400/20 to-teal-500/20 text-teal-800';
              const isInCart = cart.some((c) => c.product_id === p.product_id);
              const isLowStock = (p.stock || 0) <= (p.reorder_level || 15);

              return (
                <div
                  key={p.product_id}
                  className="plum-card group relative flex flex-col justify-between bg-white rounded-2xl border border-[#BCEEF1] shadow-[0_8px_24px_rgba(82,222,229,0.06)] hover:shadow-[0_12px_28px_rgba(82,222,229,0.14)] hover:-translate-y-1 transition-all p-4"
                >
                  <div>
                    {/* Product Image */}
                    <div className="w-full h-32 rounded-xl border border-[#BCEEF1]/60 overflow-hidden mb-3 bg-[#F0FCFD]">
                      <img
                        src={getProductImage(p)}
                        alt={p.product_name}
                        onError={(e) => {
                          e.currentTarget.onerror = null;
                          e.currentTarget.src = FALLBACK_PRODUCT_SVG;
                        }}
                        className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                      />
                    </div>

                    <div className="flex items-center justify-between text-[11px] text-[#A98AA0] mb-1">
                      <span>SKU #{p.product_id}</span>
                      <span className={`font-semibold ${isLowStock ? 'text-amber-600' : 'text-emerald-600'}`}>
                        {p.stock} units
                      </span>
                    </div>

                    <h4 className="font-heading font-semibold text-sm text-[#3B0A33] group-hover:text-[#2BB8BF] transition-colors line-clamp-1">
                      {p.product_name}
                    </h4>

                    <p className="text-xs text-[#6B4A62] mt-0.5 truncate">
                      {p.vendor_name || `Vendor #${p.vendor_id}`}
                    </p>
                  </div>

                  <div className="pt-3 mt-3 border-t border-[#BCEEF1]/60 flex items-center justify-between gap-2">
                    <span className="text-base font-bold text-[#52DEE5]">
                      {formatINR(p.price)}
                    </span>

                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => handleViewProduct(p)}
                        className="p-2 rounded-xl border border-[#BCEEF1] hover:bg-[#F0FCFD] text-[#6B4A62] transition-colors"
                        title="View details"
                      >
                        <Eye className="w-3.5 h-3.5" />
                      </button>

                      <button
                        onClick={() => handleAddToCart(p, false)}
                        className={`p-2 rounded-xl transition-all ${
                          isInCart
                            ? 'bg-emerald-600 text-white'
                            : 'bg-[#0F2C33] hover:bg-[#183C45] text-white shadow-xs'
                        }`}
                        title="Add to cart"
                      >
                        {isInCart ? <Check className="w-3.5 h-3.5" /> : <ShoppingCart className="w-3.5 h-3.5" />}
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* CART DRAWER / SLIDE-OVER */}
      <AnimatePresence>
        {isCartOpen && (
          <div className="fixed inset-0 z-50 overflow-hidden">
            {/* Backdrop */}
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setIsCartOpen(false)}
              className="absolute inset-0 bg-[#0F2C33]/60 backdrop-blur-xs"
            />

            <div className="fixed inset-y-0 right-0 max-w-full flex pl-10">
              <motion.div
                initial={{ x: '100%' }}
                animate={{ x: 0 }}
                exit={{ x: '100%' }}
                transition={{ type: 'spring', damping: 25, stiffness: 200 }}
                className="w-screen max-w-md bg-white shadow-2xl flex flex-col justify-between"
              >
                {/* Header */}
                <div className="p-6 border-b border-[#BCEEF1] flex items-center justify-between bg-[#F0FCFD]/50">
                  <div className="flex items-center gap-2.5">
                    <ShoppingCart className="w-5 h-5 text-[#52DEE5]" />
                    <h2 className="text-lg font-bold font-heading text-[#3B0A33]">
                      Your Shopping Cart ({cartItemCount})
                    </h2>
                  </div>
                  <button
                    onClick={() => setIsCartOpen(false)}
                    className="p-2 rounded-xl text-[#6B4A62] hover:bg-white transition-colors"
                  >
                    <X className="w-5 h-5" />
                  </button>
                </div>

                {/* Items List */}
                <div className="flex-1 overflow-y-auto p-6 space-y-4">
                  {cart.length === 0 ? (
                    <div className="text-center py-16 space-y-3">
                      <ShoppingBag className="w-12 h-12 text-[#BCEEF1] mx-auto" />
                      <h3 className="text-base font-bold text-[#3B0A33]">Your cart is empty</h3>
                      <p className="text-xs text-[#A98AA0]">
                        Discover recommended and catalog products to add to your order.
                      </p>
                    </div>
                  ) : (
                    cart.map((item) => (
                      <div
                        key={item.product_id}
                        className="p-4 rounded-2xl bg-[#F0FCFD]/40 border border-[#BCEEF1] flex items-center justify-between gap-3"
                      >
                        <div className="min-w-0 flex-1">
                          <h4 className="text-xs font-bold text-[#3B0A33] truncate">
                            {item.product_name}
                          </h4>
                          <span className="text-[11px] text-[#A98AA0] block">
                            {formatINR(item.price)} each
                          </span>
                          <span className="text-xs font-bold text-[#52DEE5] mt-1 block">
                            {formatINR(item.price * item.quantity)}
                          </span>
                        </div>

                        {/* Quantity Controls */}
                        <div className="flex items-center gap-2">
                          <div className="flex items-center bg-white rounded-xl border border-[#BCEEF1] p-1">
                            <button
                              onClick={() => updateCartQuantity(item.product_id, -1)}
                              className="p-1 text-[#6B4A62] hover:text-[#3B0A33]"
                            >
                              <Minus className="w-3 h-3" />
                            </button>
                            <span className="px-2 text-xs font-bold text-[#3B0A33]">
                              {item.quantity}
                            </span>
                            <button
                              onClick={() => updateCartQuantity(item.product_id, 1)}
                              className="p-1 text-[#6B4A62] hover:text-[#3B0A33]"
                            >
                              <Plus className="w-3 h-3" />
                            </button>
                          </div>

                          <button
                            onClick={() => removeFromCart(item.product_id)}
                            className="p-2 text-rose-500 hover:bg-rose-50 rounded-xl transition-colors"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                {/* Footer / Summary */}
                {cart.length > 0 && (
                  <div className="p-6 border-t border-[#BCEEF1] bg-[#F0FCFD]/30 space-y-4">
                    <div className="space-y-2 text-xs">
                      <div className="flex justify-between text-[#6B4A62]">
                        <span>Subtotal</span>
                        <span>{formatINR(cartTotal)}</span>
                      </div>
                      <div className="flex justify-between text-[#6B4A62]">
                        <span>Standard Delivery</span>
                        <span className="text-emerald-600 font-semibold">FREE</span>
                      </div>
                      <div className="flex justify-between text-sm font-bold text-[#3B0A33] pt-2 border-t border-[#BCEEF1]/60">
                        <span>Total Payable</span>
                        <span className="text-[#52DEE5] text-base">{formatINR(cartTotal)}</span>
                      </div>
                    </div>

                    <div className="p-3 rounded-xl bg-[#E0F7F8] border border-[#BCEEF1] text-[11px] text-[#0F2C33] flex items-center gap-2">
                      <ShieldCheck className="w-4 h-4 text-[#2BB8BF] shrink-0" />
                      <span>Stock automatically locked & decremented via PostgreSQL atomic transaction.</span>
                    </div>

                    <button
                      onClick={handleCheckout}
                      disabled={isCheckingOut}
                      className="w-full py-3.5 px-4 rounded-xl bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-white font-bold text-sm shadow-md hover:shadow-cyan-400/20 transition-all flex items-center justify-center gap-2 disabled:opacity-60"
                    >
                      {isCheckingOut ? (
                        <span>Processing Order...</span>
                      ) : (
                        <>
                          <span>Confirm & Place Order</span>
                          <ArrowRight className="w-4 h-4" />
                        </>
                      )}
                    </button>
                  </div>
                )}
              </motion.div>
            </div>
          </div>
        )}
      </AnimatePresence>

      {/* QUICK VIEW PRODUCT MODAL */}
      <AnimatePresence>
        {selectedProduct && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setSelectedProduct(null)}
              className="absolute inset-0 bg-[#0F2C33]/60 backdrop-blur-xs"
            />

            <motion.div
              initial={{ scale: 0.95, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.95, opacity: 0 }}
              className="relative z-10 w-full max-w-lg bg-white rounded-3xl p-6 sm:p-8 shadow-2xl border border-[#BCEEF1] space-y-6"
            >
              <div className="flex items-start justify-between">
                <div>
                  <Badge variant="category" size="sm">
                    {selectedProduct.category}
                  </Badge>
                  <h3 className="text-xl font-bold font-heading text-[#3B0A33] mt-2">
                    {selectedProduct.product_name}
                  </h3>
                  <p className="text-xs text-[#A98AA0] mt-0.5">
                    SKU #{selectedProduct.product_id.toString().padStart(5, '0')} • {selectedProduct.warehouse || 'Central Warehouse'}
                  </p>
                </div>

                <button
                  onClick={() => setSelectedProduct(null)}
                  className="p-2 rounded-xl text-[#6B4A62] hover:bg-[#F0FCFD] transition-colors"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Specs & Vendor */}
              <div className="space-y-3 p-4 rounded-2xl bg-[#F0FCFD]/50 border border-[#BCEEF1] text-xs">
                <div className="flex justify-between">
                  <span className="text-[#A98AA0]">Vendor Partner:</span>
                  <span className="font-semibold text-[#3B0A33]">{selectedProduct.vendor_name || `Vendor #${selectedProduct.vendor_id}`}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#A98AA0]">Warehouse Inventory:</span>
                  <span className="font-semibold text-emerald-600">{selectedProduct.current_stock || selectedProduct.stock} units available</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#A98AA0]">Unit Price:</span>
                  <span className="font-bold text-sm text-[#52DEE5]">{formatINR(selectedProduct.price)}</span>
                </div>
                {selectedProduct.description && (
                  <div className="pt-2 border-t border-[#BCEEF1]/60">
                    <span className="text-[#A98AA0] block mb-1">Description:</span>
                    <p className="text-[#6B4A62] leading-relaxed">{selectedProduct.description}</p>
                  </div>
                )}
              </div>

              {/* Actions */}
              <div className="flex items-center justify-end gap-3 pt-2">
                <button
                  onClick={() => setSelectedProduct(null)}
                  className="px-4 py-2.5 rounded-xl border border-[#BCEEF1] text-xs font-semibold text-[#6B4A62] hover:bg-[#F0FCFD]"
                >
                  Close
                </button>
                <button
                  onClick={() => {
                    handleAddToCart(selectedProduct, false);
                    setSelectedProduct(null);
                  }}
                  className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-[#52DEE5] to-[#2BB8BF] text-white text-xs font-bold shadow-md hover:shadow-cyan-400/20 active:scale-95 transition-all flex items-center gap-2"
                >
                  <ShoppingCart className="w-4 h-4" />
                  <span>Add to Cart</span>
                </button>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}
