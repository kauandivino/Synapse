import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "AEGIS",
    short_name: "AEGIS",
    description: "Apoio e orientação — protótipo de pesquisa.",
    start_url: "/",
    display: "standalone",
    background_color: "#f6f1f8",
    theme_color: "#2b1645",
    lang: "pt-BR",
    icons: [{ src: "/icon.svg", sizes: "any", type: "image/svg+xml" }],
  };
}
