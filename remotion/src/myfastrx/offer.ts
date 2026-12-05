// Everything price- and claim-related lives here, so a pricing change is a
// one-file edit. Current values: client brief (Oct 2026), confirmed Dec 5, 2026.
// Wording rules: "Starting at" + price, with "Introductory offer" directly
// beneath it whenever the price shows. Never "/month", never a promo code.
export const OFFER = {
  product: "Compounded Semaglutide",
  priceLead: "Starting at",
  price: "$69",
  qualifier: "Introductory offer",
  cta: "Check if I qualify",
  url: "MyFastRx.com",
  noFees: "No membership fees",
} as const;

// Tirzepatide twin, for when the client wants it: swap OFFER for this.
export const OFFER_TIRZ = {
  ...OFFER,
  product: "Compounded Tirzepatide",
  price: "$129",
} as const;

export type Offer = typeof OFFER | typeof OFFER_TIRZ;
