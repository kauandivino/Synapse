/**
 * Nível em palavras para a tela dela (D20): "Risco alto" antes de "nível 3 de 4". Os nomes vêm do edital
 * (Atenção, Moderado, Alto, Crítico / iminente); aqui só muda a ordem e a forma de ler.
 */
export function levelWords(name: string): string {
  const lower = name.toLowerCase();
  if (lower.startsWith("aten")) return "Atenção";
  if (lower.startsWith("moder") || lower.startsWith("alto") || lower.startsWith("crít") || lower.startsWith("crit")) return `Risco ${lower}`;
  return name;
}

export function levelLine(level: number | null, name: string): string {
  return level ? `${levelWords(name)} · nível ${level} de 4` : name;
}
