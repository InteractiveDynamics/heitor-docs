// Avisa a cena, o percurso e o sumário quando a página nova já está no DOM.
export function onRouteDidUpdate() {
  window.dispatchEvent(new Event('pagina-pronta'));
  // Tabela ou código que rola de lado precisa receber foco, para rolar no teclado.
  document.querySelectorAll('.tbl-wrap, .tree, pre, .markdown > table').forEach((el) => {
    if (el.scrollWidth > el.clientWidth) {
      el.tabIndex = 0;
    }
  });
}
