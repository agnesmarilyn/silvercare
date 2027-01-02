"""Self-help pages: links to the services a senior may want, such as banks and supermarkets.

These pages only link out to the companies' own sites. Nothing is stored and no
password is ever entered here. A senior must be signed in, like every other page.
"""

from flask import Blueprint, render_template

from silvercare.auth import current_user, login_required

bp = Blueprint("selfhelp", __name__)

BANKS = (
    ("DBS", "https://internet-banking.dbs.com.sg/", "DBS.png"),
    ("UOB", "https://pib.uob.com.sg/", "UOB.png"),
    ("OCBC", "https://internet.ocbc.com/internet-banking/", "OCBC.png"),
)
SUPERMARKETS = (
    ("FairPrice", "https://www.fairprice.com.sg/", "FP.png"),
    ("Cold Storage", "https://coldstorage.com.sg/", "CS.png"),
    ("Sheng Siong", "https://shengsiong.com.sg/", "SS.png"),
)


@bp.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.get("/internet-banking")
@login_required
def internet_banking():
    return render_template(
        "selfhelp/links.html",
        title_key="internetBanking",
        hint_key="bankingHint",
        links=BANKS,
        user=current_user(),
    )


@bp.get("/grocery-shopping")
@login_required
def grocery_shopping():
    return render_template(
        "selfhelp/links.html",
        title_key="groceryShopping",
        hint_key="groceryHint",
        links=SUPERMARKETS,
        user=current_user(),
    )
