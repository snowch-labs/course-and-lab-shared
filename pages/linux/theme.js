// Applies the saved theme before the page is drawn, so a reload does not flash
// the other one. The built page serves this file one folder below itself. The theme choice in Settings
// (shell/header-controls.mjs) saves it.
(function () {
  try {
    var key = new URL('../', document.currentScript.src).pathname + ':header-theme';
    var theme = sessionStorage.getItem(key) || localStorage.getItem(key);
    if (theme === 'dark' || theme === 'light') {
      document.documentElement.dataset.theme = theme;
      document.documentElement.style.colorScheme = theme;
    }
  } catch (error) {
    // Without storage the page follows the device theme.
  }
})();
