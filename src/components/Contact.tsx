"use client";
import { useLocale } from "@/i18n/LocaleProvider";
import Reveal from "./Reveal";

// TODO: replace "#" with the real WhatsApp / phone / social URLs.
const CONTACT = { whatsapp: "#", mobile: "#", phone: "#" };
const SOCIALS = [{ n: "Instagram", h: "#" }, { n: "Snapchat", h: "#" }, { n: "TikTok", h: "#" }];
const CR = "4650257998", VAT = "312630676900003";

export default function Contact() {
  const { t } = useLocale();
  return (
    <>
      <section id="contact" className="contact">
        <div className="container">
          <div className="stage contact-stage" data-stage="contact" aria-hidden />
          <Reveal><span className="label">{t.contact.label}</span></Reveal>
          <Reveal delay={0.08}><h2>{t.contact.title}</h2></Reveal>
          <Reveal delay={0.12}><div className="divider"><i /></div></Reveal>
          <Reveal delay={0.18}><p className="lead">{t.contact.body}</p></Reveal>
          <Reveal delay={0.24}>
            <div className="row">
              <a className="btn" href={t.storeUrl} target="_blank" rel="noopener noreferrer">{t.contact.store}</a>
              <a className="btn ghost" href={CONTACT.whatsapp}>{t.contact.whatsapp}</a>
              <a className="btn ghost" href={CONTACT.mobile}>{t.contact.mobile}</a>
              <a className="btn ghost" href={CONTACT.phone}>{t.contact.phone}</a>
            </div>
          </Reveal>
        </div>
      </section>
      <footer>
        <div className="container">
          <div className="legal">
            <div><span>{t.footer.cr}</span><b>{CR}</b></div>
            <div><span>{t.footer.vat}</span><b>{VAT}</b></div>
          </div>
          <div className="flinks">{t.footer.links.map((l) => <a key={l} href="#">{l}</a>)}</div>
          <div className="socials">{SOCIALS.map((s) => <a key={s.n} href={s.h} aria-label={s.n}>{s.n.slice(0, 2)}</a>)}</div>
          <div className="pay">{["Apple Pay", "STC Pay", "VISA", "Mastercard", "mada"].map((p) => <span key={p}>{p}</span>)}</div>
          <p className="copy">{t.footer.rights}</p>
        </div>
      </footer>
    </>
  );
}
