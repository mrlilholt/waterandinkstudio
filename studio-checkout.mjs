// Unknown stock and inquiry-only work must never request Stripe checkout.
export const stripeCheckoutAllowed = (availability, isPublished) =>
  availability === 'available' && isPublished === true;

// The Studio database supports these three states. Preserve the authoritative
// catalog's richer stock status separately; unknown stock is inquiry-only here.
export const studioAvailability = (availability) =>
  ['available', 'sold', 'inquiry'].includes(availability) ? availability : 'inquiry';
