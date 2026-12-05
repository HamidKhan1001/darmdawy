// Real catalogue from darmdawy.com (prices in SAR). Add `image: "/products/xxx.jpg"` to show a real photo.
export type Category = "perfumes" | "bukhoor" | "skincare";
export type Product = { id: string; cat: Category; ar: string; en: string; price: number; was?: number; image?: string };

export const products: Product[] = [
  // Perfumes
  { id: "opal", cat: "perfumes", ar: "عطر اوبال", en: "Opal Perfume", price: 448, was: 537, image: "/products/opal.jpg" },
  { id: "bos", cat: "perfumes", ar: "عطر بوس", en: "Bos Perfume", price: 448, was: 537, image: "/products/bos.jpg" },
  { id: "zeraf", cat: "perfumes", ar: "عطر زراف", en: "Zeraf Perfume", price: 448 },
  { id: "moudi", cat: "perfumes", ar: "معطر موضي", en: "Moudi Room Spray", price: 99 },
  { id: "luxury", cat: "perfumes", ar: "عطر لاكسري", en: "Luxury Perfume", price: 448, image: "/products/luxury.jpg" },
  { id: "samou", cat: "perfumes", ar: "عطر سمو", en: "Samou Perfume", price: 530, was: 636 },
  { id: "ghaym", cat: "perfumes", ar: "عطر غيم", en: "Ghaym Perfume", price: 448, was: 537 },
  { id: "ghina", cat: "perfumes", ar: "عطر غنى", en: "Ghina Perfume", price: 530, was: 636 },
  // Bukhoor, maamoul & natural oud
  { id: "latin", cat: "bukhoor", ar: "مبسوس لتين", en: "Latin Mabsous", price: 175, was: 299 },
  { id: "tijar", cat: "bukhoor", ar: "عود تيجر", en: "Tijar Oud", price: 175 },
  { id: "blue-oud", cat: "bukhoor", ar: "العود الازرق", en: "Blue Oud", price: 180 },
  { id: "luban", cat: "bukhoor", ar: "لبان ذكر", en: "Male Frankincense", price: 110 },
  { id: "mizyouna", cat: "bukhoor", ar: "مبسوس مزيونه", en: "Mizyouna Mabsous", price: 175, was: 299 },
  { id: "dhafar", cat: "bukhoor", ar: "مبسوس ظفار", en: "Dhafar Mabsous", price: 175, was: 299 },
  { id: "hisn", cat: "bukhoor", ar: "مبسوس حصن", en: "Hisn Mabsous", price: 175, was: 299 },
  { id: "mazun", cat: "bukhoor", ar: "مبسوس مزون", en: "Mazun Mabsous", price: 175, was: 299 },
  { id: "ghina-nat", cat: "bukhoor", ar: "مبسوس غنى طبيعي", en: "Ghina Natural Mabsous", price: 175, was: 299 },
  { id: "majan", cat: "bukhoor", ar: "مبسوس مجان", en: "Majan Mabsous", price: 175, was: 299 },
  // Skincare
  { id: "face-wash", cat: "skincare", ar: "غسول الوجه", en: "Face Wash", price: 99 },
  { id: "shampoo", cat: "skincare", ar: "شامبو اللبان", en: "Frankincense Shampoo", price: 99 },
  { id: "shower", cat: "skincare", ar: "سائل استحمام", en: "Shower Gel", price: 88 },
  { id: "luban-oil", cat: "skincare", ar: "زيت اللبان الجوري", en: "Frankincense Oil", price: 249 },
];
