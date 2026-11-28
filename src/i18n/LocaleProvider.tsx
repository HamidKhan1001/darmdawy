"use client";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import en, { type Dict } from "./en";
import ar from "./ar";

export type Locale = "ar" | "en";
const dicts: Record<Locale, Dict> = { ar, en };
type Ctx = { locale: Locale; t: Dict; toggle: () => void };
const LocaleCtx = createContext<Ctx>({ locale: "ar", t: ar, toggle: () => {} });

export function LocaleProvider({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState<Locale>("ar");

  useEffect(() => {
    const saved = localStorage.getItem("locale") as Locale | null;
    if (saved === "ar" || saved === "en") setLocale(saved);
  }, []);

  useEffect(() => {
    const el = document.documentElement;
    el.lang = locale;
    el.dir = dicts[locale].dir;
    localStorage.setItem("locale", locale);
  }, [locale]);

  const toggle = useCallback(() => setLocale((l) => (l === "ar" ? "en" : "ar")), []);
  return <LocaleCtx.Provider value={{ locale, t: dicts[locale], toggle }}>{children}</LocaleCtx.Provider>;
}
export const useLocale = () => useContext(LocaleCtx);
