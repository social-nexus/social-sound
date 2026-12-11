const $ = id => document.getElementById(id), inicio = Date.now();
setInterval(() => {
  const s = Math.floor((Date.now() - inicio) / 1000);
  if (s >= 12) $("tempo").textContent = "A primeira vez pode demorar um pouco. " + s + " s";
}, 1000);
// Chamada pelo programa (main.rs) quando o servidor não liga.
window.falhou = (titulo, texto, log) => {
  $("carregando").hidden = true; $("erro").hidden = false;
  $("titulo").textContent = titulo; $("texto").textContent = texto;
  $("log").textContent = log || ""; $("log").hidden = !log;
};
