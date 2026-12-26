export interface Listing {
  id: number | string;
  category: string;
  crop_name: string;
  crop_type: string;
  quantity_kg: number;
  price_per_kg: number;
  farmer_id: string;
  image_url?: string;
}

export interface CartItem {
  listing: Listing;
  qty: number;
}

const CART_STORAGE_KEY = 'agro_buyer_cart_items_v3';
const CART_INIT_KEY = 'agro_buyer_cart_initialized';

function loadCartFromStorage(): CartItem[] {
  try {
    const saved = localStorage.getItem(CART_STORAGE_KEY);
    if (saved) {
      const parsed = JSON.parse(saved);
      if (Array.isArray(parsed)) return parsed; // return even if empty — user may have cleared it
    }
    // If user already interacted with cart before, don't re-seed demo items
    if (localStorage.getItem(CART_INIT_KEY)) return [];
  } catch (e) {
    console.warn('Error reading cart from storage:', e);
  }
  return []; // start with empty cart — no demo items
}

const cartStore: CartItem[] = loadCartFromStorage();

export function getCart(): CartItem[] {
  const fresh = loadCartFromStorage();
  cartStore.length = 0;
  cartStore.push(...fresh);
  return [...cartStore]; // return a copy so React detects changes
}

export function saveCart(items: CartItem[]): void {
  cartStore.length = 0;
  cartStore.push(...items);
  try {
    localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cartStore));
    localStorage.setItem(CART_INIT_KEY, '1');
  } catch (e) {
    console.warn('Error saving cart to storage:', e);
  }
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new Event('agro_cart_updated'));
  }
}

export function addToCart(listing: Listing, qty: number = 1): CartItem[] {
  const current = getCart();
  const existing = current.find((c) => String(c.listing.id) === String(listing.id));
  if (existing) {
    existing.qty += qty;
  } else {
    current.push({ listing, qty });
  }
  saveCart(current);
  return current;
}

export function removeFromCart(listingId: string | number): CartItem[] {
  const current = getCart().filter((c) => String(c.listing.id) !== String(listingId));
  saveCart(current);
  return current;
}

export function clearCart(): void {
  cartStore.length = 0;
  try {
    localStorage.setItem(CART_STORAGE_KEY, JSON.stringify([]));
    localStorage.setItem(CART_INIT_KEY, '1');
  } catch (e) {}
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new Event('agro_cart_updated'));
  }
}
