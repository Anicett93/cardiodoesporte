// Dados que mudam: troque aqui, vale para todo o site.
window.SITE = {
  // Número de agendamento (só dígitos, com 55 + DDD). Vazio = botões levam para #agendar.
  WHATSAPP: "555137793342",
  WA_MSG: "Olá! Gostaria de agendar uma avaliação com o Dr. Andres Ferrari.",
  HERO_MODEL_URL: "assets/3d/corredor.glb",
};
(function () {
  var s = window.SITE;
  if (!s.WHATSAPP) return;
  var url = "https://wa.me/" + s.WHATSAPP + "?text=" + encodeURIComponent(s.WA_MSG);
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("[data-wa]").forEach(function (a) {
      a.href = url; a.target = "_blank"; a.rel = "noopener";
    });
  });
})();
