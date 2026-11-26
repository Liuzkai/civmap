// Country selection (?country=cn or <html data-country="cn">) and lightweight i18n helpers.

function detectCountry() {
  try {
    const q = new URLSearchParams(location.search).get("country");
    if (q === "cn" || q === "us") return q;
  } catch { /* ignore */ }
  const attr = typeof document !== "undefined" ? document.documentElement?.dataset?.country : "";
  return attr === "cn" ? "cn" : "us";
}

export const COUNTRY = detectCountry();
export const IS_CN = COUNTRY === "cn";
export const DATA_DIR = IS_CN ? "data-cn" : "data";
export const LOCALE = IS_CN ? "zh-CN" : "en-US";
export const CURRENCY_SYM = IS_CN ? "¥" : "$";
export const STORAGE_PREFIX = IS_CN ? "civcn." : "civusa.";

export const t = (usText, cnText) => (IS_CN ? cnText : usText);

export function countryUrl(target) {
  const u = new URL(location.href);
  u.searchParams.delete("country");
  const qs = u.searchParams.toString();
  const suffix = (qs ? "?" + qs : "") + u.hash;
  if (target === "cn") {
    if (u.pathname.endsWith("/cn.html")) return u.pathname + suffix;
    if (u.pathname.endsWith("/index.html")) return u.pathname.replace(/\/index\.html$/, "/cn.html") + suffix;
    if (u.pathname.endsWith("/")) return u.pathname + "cn.html" + suffix;
    u.searchParams.set("country", "cn");
    return u.pathname + "?" + u.searchParams.toString() + u.hash;
  }
  if (u.pathname.endsWith("/cn.html")) {
    return u.pathname.replace(/\/cn\.html$/, "/") + suffix;
  }
  return u.pathname + suffix;
}
