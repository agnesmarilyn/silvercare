# Bug fixes

## 2026-12-11: text size buttons had little effect

- **Problem:** on the home page, most text stayed the same size.
- **Cause:** most sizes are in `rem`, which follows the `html` element, but the buttons changed only the body.
- **Fix:** the `html` size now follows the same setting.

## 2026-12-11: text running off small phone screens

- **Problem:** Tamil text was wider than a 360 px screen, and the language panel was taller than a 320 x 568 px screen, hiding its close button.
- **Cause:** large headings could not wrap, and the panel had no maximum height.
- **Fix:** long words now wrap, Tamil headings are smaller, and the panel scrolls.
