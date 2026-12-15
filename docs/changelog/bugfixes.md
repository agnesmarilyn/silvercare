# Bug fixes

## 2026-12-15: activity update applied to the wrong screens

- **Problem:** Home and My plans changed to the kampung makan activity even
  though only Find activities was meant to change.
- **Cause:** the replacement was applied to every screen using the Chair yoga
  label.
- **Fix:** restored Chair yoga on Home and My plans; the new title and icon are
  limited to Find activities.
- **Regression risk:** low. A regression test checks all three screen sections.

## 2026-12-15: activity label and artwork no longer matched

- **Problem:** the Chair yoga title and illustration did not match the requested
  kampung makan activity.
- **Cause:** the activity label and icon were still configured for Chair yoga.
- **Fix:** updated the title and decorative icon across Home, My plans and Find
  activities.
- **Regression risk:** low. The existing time and venue remain unchanged; tests
  verify the replacement title and image on all three cards.

## 2026-12-15: home banner looked too small and low

- **Problem:** the banner looked undersized, and its artwork sat too low.
- **Cause:** reducing the image width shrank the entire scene instead of raising
  the artwork within the banner.
- **Fix:** restored the banner to full width and shifted it upward while keeping
  its natural proportions.
- **Regression risk:** low. A small amount of sky is clipped at the top; check
  that the garden and people remain visible at desktop and mobile widths.

## 2026-12-14: a damaged saved language blanked every label

- **Problem:** if the browser's saved language was a word such as `constructor`,
  all translated text disappeared.
- **Cause:** the check also accepted names that every JavaScript object has.
- **Fix:** only the languages in the translations file are accepted.
- **Regression risk:** low. No automated test runs the browser script.

## 2026-12-13: diagram unreadable in draw.io's dark theme

- **Problem:** the title and some labels turned pale on a white page, and the zones turned dark.
- **Cause:** draw.io changes a diagram's colours to suit a dark theme, and on some setups the page stays white.
- **Fix:** the file now sets a white page and turns colour adapting off (`adaptiveColors="none"`).
- **Regression risk:** medium. A newly drawn or rebuilt file would lose the setting, so check it in dark mode.

## 2026-12-11: text size buttons had little effect

- **Problem:** on the home page, most text stayed the same size.
- **Cause:** most sizes are in `rem`, which follows the `html` element, but the buttons changed only the body.
- **Fix:** the `html` size now follows the same setting.
- **Regression risk:** low. A fixed size on `html` would break it again; a test checks this.

## 2026-12-11: text running off small phone screens

- **Problem:** Tamil text was wider than a 360 px screen, and the language panel was taller than a 320 x 568 px screen, hiding its close button.
- **Cause:** large headings could not wrap, and the panel had no maximum height.
- **Fix:** long words now wrap, Tamil headings are smaller, and the panel scrolls.
- **Regression risk:** medium. No automated test covers it, so check new text at 360 px in Tamil.

## 2026-12-11: demo buttons still claimed to have acted

- **Problem:** "Access settings" said the settings had opened, and "I have seen this reminder" said it was marked as seen. Neither happened.
- **Cause:** an earlier change reworded the other demo messages but missed these two, and no test covered them.
- **Fix:** both now say "Demo only". A test checks every demo button in all three languages.
- **Regression risk:** low. The new Chinese and Tamil wording needs a fluent speaker's check.

## 2026-12-11: messages disappeared early

- **Problem:** pressing a second button soon after the first hid the second message too early.
- **Cause:** the first message's timer kept running.
- **Fix:** a new message now cancels the earlier timer.
- **Regression risk:** low.

## 2026-12-11: language panel and buttons did not work fully with keyboards and screen readers

- **Problem:** Escape did not close the panel, Tab could reach the page behind it, and selected phrases and high contrast were not announced.
- **Cause:** the panel only looked like a dialog, and those buttons had no pressed state.
- **Fix:** the panel is now a native dialog, and the buttons report whether they are pressed.
- **Regression risk:** low. A pressed high contrast button now also turns green.

## 2026-12-11: "Wed 16" was not translated

- **Problem:** the date label on My plans stayed in English in Chinese and Tamil.
- **Cause:** the label was not linked to a translation.
- **Fix:** it now uses the translations file.
- **Regression risk:** low. New text must be linked the same way; tests cannot spot plain English text.

## 2026-12-11: deployment check could pass with a broken home page

- **Problem:** a deployment passed if the health page worked, even if the home page did not. Connection errors were hidden.
- **Cause:** the check opened only `/health` and discarded error messages.
- **Fix:** it now opens the home page too and shows errors.
- **Regression risk:** low. It expects the word "SilverCare" on the home page.
