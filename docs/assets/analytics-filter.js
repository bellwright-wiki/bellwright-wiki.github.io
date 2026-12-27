(() => {
  "use strict";

  const suspiciousResolutions = [
    { width: 1280, height: 1200 }, // Singapore bots
  ];
  const { width, height } = window.screen;

  window.__bwAllowAnalytics = !suspiciousResolutions.some(
    (resolution) => resolution.width === width && resolution.height === height,
  );
})();
