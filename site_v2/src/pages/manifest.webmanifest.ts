// The app manifest: the product name and the app icons, the mark on the dark ground.
import type { APIRoute } from "astro";
import { BRAND } from "../i18n/strings";
import icon192 from "../assets/icons/icon-192.png?url";
import icon512 from "../assets/icons/icon-512.png?url";

const GROUND = "#0d0f13";

export const GET: APIRoute = () => {
  const manifest = {
    name: BRAND,
    short_name: BRAND,
    start_url: "/",
    background_color: GROUND,
    theme_color: GROUND,
    icons: [
      { src: icon192, sizes: "192x192", type: "image/png", purpose: "any maskable" },
      { src: icon512, sizes: "512x512", type: "image/png", purpose: "any maskable" },
    ],
  };
  return new Response(`${JSON.stringify(manifest, null, 2)}\n`, {
    headers: { "Content-Type": "application/manifest+json" },
  });
};
