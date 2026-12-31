/**
 * Maps catalog products and categories to crisp studio product images served from /images/products/.
 * Uses product-specific keyword rules and ID variations across 13 distinct studio photos.
 */

const CATEGORY_IMAGE_MAP = {
  'fashion & apparel': '/images/products/fashion.jpg',
  'jewelry & luxury': '/images/products/jewelry.jpg',
  'consumer electronics': '/images/products/electronics.jpg',
  'home & living': '/images/products/home.jpg',
  'gourmet & beverage': '/images/products/gourmet.jpg',
  'accessories': '/images/products/accessories.jpg',
  'beauty & wellness': '/images/products/beauty.jpg',
  'fragrance & care': '/images/products/fragrance.jpg',
};

export function getProductImage(product) {
  if (!product) return '/images/products/fashion.jpg';
  if (product.image_url) return product.image_url;

  const name = (product.product_name || '').toLowerCase();
  const category = (product.category || '').toLowerCase();
  const pid = Number(product.product_id || 0);

  // Specific product type matches first
  if (name.includes('laptop') || name.includes('ultrabook')) {
    return '/images/products/laptop.jpg';
  }
  if (name.includes('watch') || name.includes('chronograph') || name.includes('timepiece')) {
    return '/images/products/watch.jpg';
  }
  if (name.includes('sneaker') || name.includes('shoe') || name.includes('footwear')) {
    return '/images/products/sneakers.jpg';
  }
  if (name.includes('camera') || name.includes('lens') || name.includes('mirrorless')) {
    return '/images/products/camera.jpg';
  }
  if (name.includes('headphone') || name.includes('speaker') || name.includes('turntable') || name.includes('dac') || name.includes('cable')) {
    return '/images/products/electronics.jpg';
  }
  if (name.includes('cup') || name.includes('bowl') || name.includes('dining') || name.includes('carafe') || name.includes('throw') || name.includes('linen')) {
    return '/images/products/home.jpg';
  }
  if (name.includes('bangle') || name.includes('ring') || name.includes('earring') || name.includes('choker') || name.includes('bracelet') || name.includes('pearl') || name.includes('gold') || name.includes('necklace')) {
    return pid % 2 === 1 ? '/images/products/jewelry_alt.jpg' : '/images/products/jewelry.jpg';
  }
  if (name.includes('bag') || name.includes('wallet') || name.includes('duffle') || name.includes('belt') || name.includes('cardholder') || name.includes('backpack')) {
    return '/images/products/accessories.jpg';
  }
  if (name.includes('serum') || name.includes('toner') || name.includes('balm') || name.includes('soufflé') || name.includes('face')) {
    return '/images/products/beauty.jpg';
  }
  if (name.includes('parfum') || name.includes('cologne') || name.includes('candle') || name.includes('incense') || name.includes('fragrance')) {
    return '/images/products/fragrance.jpg';
  }
  if (name.includes('coffee') || name.includes('espresso') || name.includes('tea') || name.includes('matcha') || name.includes('wine') || name.includes('honey') || name.includes('cheese') || name.includes('caviar') || name.includes('wagyu') || name.includes('olive oil') || name.includes('beans')) {
    return '/images/products/gourmet.jpg';
  }

  return CATEGORY_IMAGE_MAP[category] || '/images/products/fashion.jpg';
}

export const FALLBACK_PRODUCT_SVG =
  'data:image/svg+xml;utf8,' +
  encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120" viewBox="0 0 120 120">
      <rect width="120" height="120" rx="16" fill="#E0F7F8"/>
      <rect x="28" y="34" width="64" height="52" rx="10" fill="#52DEE5" fill-opacity="0.25" stroke="#2BB8BF" stroke-width="3"/>
      <path d="M44 34v-4a16 16 0 0 1 32 0v4" fill="none" stroke="#2BB8BF" stroke-width="3"/>
    </svg>`
  );
