"use client";
import { AnimatePresence, m } from "framer-motion";
import { useState } from "react";
import { useLocale } from "@/i18n/LocaleProvider";
import { products, type Category } from "@/data/products";
import { artFor } from "./Art";
import Reveal from "./Reveal";

const cats: Category[] = ["perfumes", "bukhoor", "skincare"];

export default function Shop() {
  const { t, locale } = useLocale();
  const [cat, setCat] = useState<Category>("perfumes");
  const list = products.filter((p) => p.cat === cat);
  return (
    <section id="shop">
      <div className="container">
        <Reveal><span className="label">{t.shop.label}</span></Reveal>
        <Reveal delay={0.08}><h2>{t.shop.title}</h2></Reveal>
        <div className="tabs" role="tablist">
          {cats.map((c) => (
            <button key={c} role="tab" aria-selected={cat === c} className={`tab ${cat === c ? "active" : ""}`} onClick={() => setCat(c)}>
              {cat === c && <m.span layoutId="tab-bg" className="bg" transition={{ type: "spring", stiffness: 400, damping: 32 }} />}
              {t.shop.tabs[c]}
            </button>
          ))}
        </div>
        <AnimatePresence mode="wait">
          <m.div key={cat} className="products" initial="hide" animate="show" exit="hide"
            variants={{ show: { transition: { staggerChildren: 0.035 } }, hide: { transition: { staggerChildren: 0.02 } } }}>
            {list.map((p) => {
              const off = p.was ? Math.round((1 - p.price / p.was) * 100) : 0;
              return (
                <m.article key={p.id} className="product"
                  variants={{ hide: { opacity: 0, y: 14 }, show: { opacity: 1, y: 0, transition: { duration: 0.5, ease: [0.22, 1, 0.36, 1] } } }}>
                  <div className="thumb">
                    {off > 0 && <span className="badge">{off}% {t.shop.off}</span>}
                    {p.image ? <img src={p.image} alt={locale === "ar" ? p.ar : p.en} /> : artFor(p.cat, p.id)}
                  </div>
                  <div className="info">
                    <h4>{locale === "ar" ? p.ar : p.en}</h4>
                    <div className="price">
                      <b className={p.was ? "sale" : ""}>{p.price} {t.currency}</b>
                      {p.was && <s>{p.was}</s>}
                    </div>
                    <a className="add" href={t.storeUrl} target="_blank" rel="noopener noreferrer">{t.shop.add}</a>
                  </div>
                </m.article>
              );
            })}
          </m.div>
        </AnimatePresence>
        <div className="center">
          <a className="btn ghost" href={t.storeUrl} target="_blank" rel="noopener noreferrer">{t.shop.all}</a>
        </div>
      </div>
    </section>
  );
}
