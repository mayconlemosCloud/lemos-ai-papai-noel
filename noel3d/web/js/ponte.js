// Identificador aleatório por aba. A senha e o endereço ficam na Vercel.
export function aparelho() {
  try {
    sessionStorage.removeItem('ia');
    const id = sessionStorage.getItem('ia_aparelho') || crypto.randomUUID();
    sessionStorage.setItem('ia_aparelho', id);
    return id;
  } catch {
    return crypto.randomUUID();
  }
}
