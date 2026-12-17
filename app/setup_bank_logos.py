from pathlib import Path

static = Path("silvercare/static")

banks = ["DBS.Png", "UOB.Png", "OCBC.PNG"]

print("\nCHECKING BANK LOGOS")
for name in banks:
    path = static / name
    if path.exists():
        print(f"[OK] {name}")
    else:
        print(f"[MISSING] {name}")

if not all((static / name).exists() for name in banks):
    raise SystemExit("\nPlease place all three logos inside silvercare/static.")

js = r"""
(function () {
    if (!location.pathname.startsWith('/internet-banking')) return;

    const banks = [
        {name: 'DBS', file: 'DBS.Png'},
        {name: 'UOB', file: 'UOB.Png'},
        {name: 'OCBC', file: 'OCBC.PNG'}
    ];

    function addLogos() {
        banks.forEach(bank => {
            const existing = document.querySelector(
                '[data-bank-logo="' + bank.name + '"]'
            );
            if (existing) return;

            const elements = [...document.querySelectorAll('body *')];

            const label = elements.find(el =>
                el.children.length === 0 &&
                el.textContent.trim().toLowerCase() === bank.name.toLowerCase()
            );

            if (!label) {
                console.warn('Bank label not found:', bank.name);
                return;
            }

            const host = label.closest(
                'a, button, [role="button"], li, article, .card, .tile'
            ) || label.parentElement;

            if (!host) return;

            const img = document.createElement('img');
            img.src = '/static/' + bank.file;
            img.alt = bank.name;
            img.dataset.bankLogo = bank.name;

            Object.assign(img.style, {
                height: '48px',
                width: 'auto',
                maxWidth: '110px',
                objectFit: 'contain',
                marginRight: '15px',
                verticalAlign: 'middle'
            });

            host.insertBefore(img, host.firstChild);
        });
    }

    document.addEventListener('DOMContentLoaded', addLogos);
    addLogos();

    new MutationObserver(addLogos).observe(document.body, {
        childList: true,
        subtree: true
    });
})();
"""

(static / "bank-icons.js").write_text(js, encoding="utf-8")
print("\n[OK] Created bank-icons.js")
