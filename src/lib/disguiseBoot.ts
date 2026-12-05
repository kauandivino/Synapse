// Sem "use client": usado pelo layout (servidor) para injetar o script antes da pintura.
export const DISGUISE_KEY = "caderno.ui";
export const DISGUISE_TITLE = "Caderno de Receitas";

/** Roda antes da pintura: com o disfarce ligado, o AEGIS não aparece nem por um instante (D22). */
export const DISGUISE_BOOT_SCRIPT = `try{if(localStorage.getItem("${DISGUISE_KEY}")==="1"&&location.pathname.indexOf("/demo")!==0){document.documentElement.classList.add("dz");document.title="${DISGUISE_TITLE}"}}catch(e){}`;
