// Gold line-art silhouettes used until real product photos are added (see src/data/products.ts).
import type { Category } from "@/data/products";

const g = "#c9a27a", g2 = "#ecd2a8";
export function Emblem({ size = 34 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="-50 -50 100 100" fill="none" stroke={g} strokeWidth="2.2" aria-hidden>
      {Array.from({ length: 12 }).map((_, i) => (
        <ellipse key={i} rx="6" ry="17" cy="-30" transform={`rotate(${i * 30})`} />
      ))}
      <circle r="10" fill={g} stroke="none" />
    </svg>
  );
}
export function Bottle() {
  return (
    <svg viewBox="0 0 100 160" fill="none" strokeWidth="2">
      <path d="M50 6c4 0 5 4 5 7 8 4 14 10 14 19-6 3-8 8-8 12H39c0-4-2-9-8-12 0-9 6-15 14-19 0-3 1-7 5-7z" fill={g} stroke={g2} />
      <rect x="44" y="46" width="12" height="9" fill={g} stroke={g2} />
      <rect x="22" y="55" width="56" height="95" rx="10" fill="rgba(236,210,168,.18)" stroke={g2} />
      <rect x="27" y="88" width="46" height="57" rx="6" fill="#e3c27a" opacity=".75" />
      <circle cx="50" cy="102" r="9" fill="#2f352f" stroke={g2} />
    </svg>
  );
}
export function Jar() {
  return (
    <svg viewBox="0 0 100 100" fill="none" strokeWidth="2">
      <rect x="20" y="22" width="60" height="16" rx="4" fill={g} stroke={g2} />
      <rect x="18" y="38" width="64" height="48" rx="8" fill="rgba(60,40,28,.85)" stroke={g2} />
      <circle cx="50" cy="62" r="10" stroke={g2} />
    </svg>
  );
}
export function Pump() {
  return (
    <svg viewBox="0 0 100 160" fill="none" strokeWidth="2">
      <path d="M40 8h24l6 6h-18v14H44V14h-4z" fill={g} stroke={g2} />
      <rect x="40" y="28" width="16" height="12" fill={g} stroke={g2} />
      <rect x="28" y="40" width="40" height="110" rx="10" fill="rgba(180,215,222,.18)" stroke={g2} />
      <rect x="32" y="90" width="32" height="56" rx="6" fill="#e3c27a" opacity=".6" />
    </svg>
  );
}
export const artFor = (cat: Category, id?: string) =>
  cat === "perfumes" ? (id === "moudi" ? <Pump /> : <Bottle />) : cat === "bukhoor" ? <Jar /> : <Pump />;
