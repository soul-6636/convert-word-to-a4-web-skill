const pages = Array.from(document.querySelectorAll('[data-print="page"]'));
const pageStatus = document.querySelector('#page-status');
const printButton = document.querySelector('#print-button');

if (pageStatus) pageStatus.textContent = `共 ${pages.length} 页`;
if (printButton) printButton.addEventListener('click', () => window.print());

