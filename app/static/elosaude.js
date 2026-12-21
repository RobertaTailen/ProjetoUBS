/* EloSaúde — utilitários compartilhados de interface (Fase 07-UX). Sem dependências. */
const ES = (() => {
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // ---- vocabulário para pessoas (nada de códigos internos na tela)
  const STATUS = { AGENDADA: "Agendada", CONFIRMADA: "Confirmada", COMPARECEU: "Compareceu", FALTOU: "Faltou", CANCELADA: "Cancelada" };
  const STATUS_PACIENTE = { AGENDADA: "Falta confirmar", CONFIRMADA: "Confirmada", COMPARECEU: "Você compareceu", FALTOU: "Falta registrada", CANCELADA: "Cancelada" };
  const badge = (s, paciente = false) => `<span class="badge st-${esc(s)}">${esc((paciente ? STATUS_PACIENTE : STATUS)[s] || s)}</span>`;
  const TIPOS = { medico: "Médico", enfermeiro: "Enfermeiro", dentista: "Dentista" };
  const ATENDIMENTOS = { medico: "Clínica geral", enfermeiro: "Enfermagem", dentista: "Odontologia" };

  // ---- datas (os horários da API não trazem fuso: são horários locais da UBS)
  const SEMANA = ["domingo", "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado"];
  const MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"];
  const data = s => new Date(s.length === 10 ? s + "T12:00:00" : s);
  const hora = s => s.slice(11, 16);
  const diaCurto = s => `${s.slice(8, 10)}/${s.slice(5, 7)}`;
  const hojeISO = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  const somaDias = (iso, n) => { const x = data(iso); x.setDate(x.getDate() + n); return new Date(x.getTime() - x.getTimezoneOffset() * 60000).toISOString().slice(0, 10); };
  function diaRelativo(iso) {
    const h = hojeISO();
    return iso === h ? "hoje" : iso === somaDias(h, 1) ? "amanhã" : iso === somaDias(h, -1) ? "ontem" : "";
  }
  /** "terça-feira, 23 de dezembro" (com "hoje"/"amanhã" quando for o caso) */
  function diaLongo(s) {
    const d = data(s), rel = diaRelativo(s.slice(0, 10));
    return `${rel ? rel + " · " : ""}${SEMANA[d.getDay()]}, ${d.getDate()} de ${MESES[d.getMonth()]}`;
  }
  const diaSemanaCurto = s => SEMANA[data(s).getDay()].replace("-feira", "");
  const quando = s => `${diaSemanaCurto(s)}, ${diaCurto(s)} às ${hora(s)}`;

  /** "Maria Aparecida" -> "Maria"; "Dra. Ana Souza" -> "Dra. Ana" */
  function primeiroNome(nome) {
    const p = String(nome || "").trim().split(/\s+/);
    return /^(dr|dra|enf|sr|sra|prof)\.?$/i.test(p[0]) && p[1] ? `${p[0]} ${p[1]}` : p[0] || "";
  }

  // ---- aviso temporário (sucesso/erro), anunciado a leitores de tela
  let tToast;
  function toast(texto, tipo = "sucesso") {
    let t = $("toast");
    if (!t) { t = document.createElement("div"); t.id = "toast"; document.body.appendChild(t); }
    t.setAttribute("role", tipo === "erro" ? "alert" : "status");
    t.className = tipo === "erro" ? "erro" : tipo === "sucesso" ? "sucesso" : "";
    t.textContent = texto; t.style.display = "block";
    clearTimeout(tToast); tToast = setTimeout(() => { t.style.display = "none"; }, tipo === "erro" ? 9000 : 5500);
  }

  // ---- confirmação em diálogo acessível (substitui window.confirm)
  function confirmar({ titulo, texto = "", ok = "Confirmar", voltar = "Voltar", perigo = false }) {
    return new Promise(resolve => {
      const d = document.createElement("dialog");
      d.id = "esConfirma"; d.setAttribute("aria-labelledby", "esConfirmaT");
      d.innerHTML = `<h2 id="esConfirmaT">${esc(titulo)}</h2><p>${esc(texto)}</p>
        <div class="acoes"><button type="button" class="btn sec" data-r="0">${esc(voltar)}</button>
        <button type="button" class="btn ${perigo ? "perigo" : ""}" data-r="1">${esc(ok)}</button></div>`;
      let r = false;
      d.addEventListener("click", e => { const b = e.target.closest("button[data-r]"); if (b) { r = b.dataset.r === "1"; d.close(); } });
      d.addEventListener("close", () => { d.remove(); resolve(r); });
      document.body.appendChild(d); d.showModal();
      d.querySelector(perigo ? "[data-r='0']" : "[data-r='1']").focus();   // ação destrutiva começa em "Voltar"
    });
  }

  // ---- blocos de interface reutilizáveis
  const vazio = (texto, icone = "🗓️") => `<div class="estado-vazio"><span class="icone" aria-hidden="true">${icone}</span>${esc(texto)}</div>`;
  const carregando = (texto = "Carregando…") => `<div class="carregando" role="status">${esc(texto)}</div>`;

  /** Mensagem humana para o erro devolvido pela API (RFC 7807 da aplicação). */
  function mensagemErro(d, status) {
    let det = d && d.detail;
    if (Array.isArray(det)) det = det.map(x => x.msg).join("; ");
    det = String(det || "").replaceAll("Value error, ", "");
    if (status === 403) return det || "Você não tem permissão para fazer isso.";
    if (status === 429) return "Muitas tentativas em pouco tempo. Aguarde alguns segundos e tente de novo.";
    if (status >= 500) return "O sistema não conseguiu concluir agora. Nada foi alterado. Tente de novo em instantes.";
    return det || (d && d.title) || "Não foi possível concluir. Tente novamente.";
  }
  return { $, esc, STATUS, badge, TIPOS, ATENDIMENTOS, data, hora, diaCurto, hojeISO, somaDias, diaLongo, diaSemanaCurto, quando, primeiroNome, toast, confirmar, vazio, carregando, mensagemErro };
})();
