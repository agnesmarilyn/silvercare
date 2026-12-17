from pathlib import Path
import re
import shutil

template = Path("silvercare/templates/internet_banking.html")
css_file = Path("silvercare/static/site.css")

if not template.exists() or not css_file.exists():
    raise SystemExit("ERROR: Template or CSS file not found. No changes made.")

html = template.read_text(encoding="utf-8")
css = css_file.read_text(encoding="utf-8")

# Back up both files
shutil.copy2(template, str(template) + ".before-bank-fix")
shutil.copy2(css_file, str(css_file) + ".before-bank-fix")

# Remove the old inline bank styles that conflict with site.css
html, count = re.subn(
    r"<style>.*?</style>",
    "",
    html,
    count=1,
    flags=re.DOTALL | re.IGNORECASE
)

if count != 1:
    raise SystemExit("ERROR: Could not locate the inline style block. No changes made.")

# Clean bank layout styles
new_css = """

/* INTERNET BANKING BANK BUTTONS */
.bank-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
    width: 100%;
    max-width: 900px;
    margin: 28px auto;
    align-items: stretch;
}

.bank-grid .bank-card {
    box-sizing: border-box;
    position: relative;
    display: flex;
    flex-direction: row;
    align-items: center;
    justify-content: center;
    gap: 12px;
    min-width: 0;
    min-height: 100px;
    padding: 16px;
    overflow: hidden;
    background: #ffffff;
    border: 1px solid #e1e5eb;
    border-radius: 14px;
    text-decoration: none;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.bank-grid .bank-card img {
    display: block;
    width: auto;
    max-width: 80px;
    height: auto;
    max-height: 48px;
    object-fit: contain;
    flex: 0 1 auto;
    margin: 0;
}

.bank-grid .bank-card span {
    font-size: 18px;
    font-weight: 700;
    white-space: nowrap;
    color: #263445;
}

.bank-grid .bank-card.uob,
.bank-grid .bank-card.ocbc {
    flex-direction: row;
    justify-content: center;
    text-align: center;
}

.bank-grid .bank-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 5px 14px rgba(0, 0, 0, 0.10);
}

.bank-grid .bank-card:focus-visible {
    outline: 3px solid #3977c3;
    outline-offset: 3px;
}

@media (max-width: 600px) {
    .bank-grid {
        grid-template-columns: 1fr;
        gap: 12px;
    }

    .bank-grid .bank-card {
        min-height: 82px;
    }
}

/* END INTERNET BANKING BANK BUTTONS */
"""

if "/* INTERNET BANKING BANK BUTTONS */" in css:
    css = re.sub(
        r"/\* INTERNET BANKING BANK BUTTONS \*/.*?/\* END INTERNET BANKING BANK BUTTONS \*/",
        new_css.strip(),
        css,
        flags=re.DOTALL
    )
else:
    css += "\n" + new_css

template.write_text(html, encoding="utf-8")
css_file.write_text(css, encoding="utf-8")

print("SUCCESS: Bank layout CSS applied.")
print("SUCCESS: Old inline bank styles removed.")
print("Backups created:")
print(str(template) + ".before-bank-fix")
print(str(css_file) + ".before-bank-fix")
