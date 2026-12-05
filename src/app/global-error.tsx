"use client"; // substitui o layout raiz quando ele falha: precisa de <html> e <body> próprios

// global-error não recebe os estilos globais; por isso o estilo mínimo vai inline.
export default function GlobalError({ retry }: { error: unknown; retry: () => void }) {
  const button = { display: "block", padding: "0.9rem", borderRadius: 12, textAlign: "center" as const, fontWeight: 700, textDecoration: "none", margin: "0.5rem 0" };
  return (
    <html lang="pt-BR">
      <body style={{ fontFamily: "system-ui, sans-serif", background: "#f6f1f8", color: "#23132f", margin: 0 }}>
        <title>AEGIS</title>
        <main style={{ maxWidth: 520, margin: "0 auto", padding: "2rem 1.2rem" }} role="alert">
          <h1 style={{ marginTop: 0 }}>Algo não funcionou</h1>
          <p>Os canais de ajuda continuam disponíveis. Nada do que você respondeu foi salvo.</p>
          <a href="tel:190" style={{ ...button, background: "#c4243f", color: "#fff" }}>
            Em perigo agora: ligar 190
          </a>
          <a href="tel:180" style={{ ...button, background: "#fff", color: "#2b1645", border: "1px solid #e2d3f6" }}>
            Orientação: ligar 180 (24 horas, gratuito)
          </a>
          <button type="button" onClick={() => retry()} style={{ ...button, width: "100%", border: "none", background: "#2b1645", color: "#fff", cursor: "pointer" }}>
            Tentar de novo
          </button>
          <button
            type="button"
            onClick={() => window.location.replace("https://www.google.com/search?q=previs%C3%A3o+do+tempo")}
            style={{ ...button, width: "100%", background: "#f19ccd", color: "#2b1645", border: "none", cursor: "pointer" }}
          >
            Sair rápido
          </button>
        </main>
      </body>
    </html>
  );
}
