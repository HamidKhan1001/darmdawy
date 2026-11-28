// All visible copy lives here (Arabic counterpart in ar.ts). Products live in src/data/products.ts.
const en = {
  brand: "Dar Madawi",
  brandSub: "Oman",
  dir: "ltr",
  storeUrl: "https://darmdawy.com/",
  currency: "SAR",
  nav: { story: "Our story", collections: "Collections", shop: "Shop", contact: "Contact", lang: "عربي", cta: "Shop now" },
  hero: {
    eyebrow: "Dar Madawi Oman",
    title: ["Not every scent", "is forgotten…", "some stay forever."],
    sub: "Oriental perfumes, luxury bukhoor and warm maamoul, chosen with care.",
    cta: "Shop the collection",
    scroll: "Scroll",
  },
  marquee: "Welcome, where beauty begins",
  story: {
    label: "Our story",
    title: "The soul of the East, in every drop.",
    body: "At Dar Madawi, we craft a one-of-a-kind experience through the depth of oriental perfumes, the magic of luxury bukhoor, the warmth of maamoul, and the luxury of personal care and scented frankincense. Every product is chosen for you with care.",
  },
  collections: {
    label: "Collections",
    title: "Three worlds of fragrance",
    shop: "Explore",
    items: {
      perfumes: { title: "Perfumes", body: "Oriental perfumes in ornate, crowned bottles." },
      bukhoor: { title: "Bukhoor, Maamoul & Natural Oud", body: "Luxury bukhoor, warm maamoul and pure oud." },
      skincare: { title: "Skin care", body: "Frankincense-based care for body and face." },
    },
  },
  shop: {
    label: "The shop",
    title: "Signature pieces",
    tabs: { perfumes: "Perfumes", bukhoor: "Bukhoor & Oud", skincare: "Skin care" },
    add: "Add to cart",
    off: "off",
    all: "View all in store",
  },
  contact: {
    label: "Contact",
    title: "Let's talk fragrance.",
    body: "Reach us on WhatsApp or visit the store to place your order.",
    store: "Visit the store",
    whatsapp: "WhatsApp",
    mobile: "Mobile",
    phone: "Phone",
  },
  footer: {
    cr: "Commercial registration",
    vat: "VAT number",
    rights: "© 2026 Dar Madawi. All rights reserved.",
    links: ["Exchange & return policy", "Terms of use & privacy"],
  },
};
export default en;
export type Dict = typeof en;
