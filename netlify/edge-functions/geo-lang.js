// Home page language by country: visitors outside Israel who open https://tomizs.com/
// are sent to the English home page (/en/). Israel stays Hebrew.
// Only the home page "/" runs this (see netlify.toml), every other address is untouched.
//
// Who is never redirected:
// - anyone whose choice is saved in the "tomiz_lang" cookie (set by the language switch in
//   the site header, see assets/site.js). "he" keeps Hebrew, "en" always goes to English;
// - an address with ?lang=he (a link that must open in Hebrew anywhere in the world);
// - search engines and link-preview bots (Googlebot crawls from the US and must see Hebrew);
// - visitors whose country is unknown.
// The country comes from Netlify's geolocation of the IP address. Nothing is stored about
// the visitor, and no personal details are asked for.

const HOME_COUNTRY = 'IL';
const COOKIE = 'tomiz_lang';
const BOTS = /bot|crawl|spider|slurp|preview|facebookexternalhit|facebookcatalog|meta-external|whatsapp|telegram|skype|linkedin|embedly|pinterest|quora|vkshare|discord|slack|lighthouse|pagespeed|headless/i;

export default async (request, context) => {
  const url = new URL(request.url);
  const cookie = context.cookies.get(COOKIE);
  const ua = request.headers.get('user-agent') || '';

  if (url.searchParams.get('lang') === 'he') {
    context.cookies.set({ name: COOKIE, value: 'he', path: '/', maxAge: 60 * 60 * 24 * 365, sameSite: 'Lax' });
    return context.next();
  }
  if (cookie === 'he' || BOTS.test(ua)) return context.next();

  const country = context.geo?.country?.code;
  const toEnglish = cookie === 'en' || (country && country !== HOME_COUNTRY);
  if (!toEnglish) return context.next();

  return new Response(null, {
    status: 302,
    headers: {
      Location: '/en/' + url.search,  // keeps utm_ and other campaign parameters
      'Cache-Control': 'private, no-store',
      Vary: 'Cookie, User-Agent',
    },
  });
};
