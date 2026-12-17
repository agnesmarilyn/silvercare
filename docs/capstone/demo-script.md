# SilverCare SG — demo script

Use the live site at <https://app-silvercare-6u6bnx.azurewebsites.net>. The
demo accounts come from `app/silvercare/demo_data.py`; the owner set their
passwords when running `seed_demo.py`, so ask the owner for them — they are not
stored in this repository.

- Administrator: `admin`
- Senior (used below): `mei.lim` (Mei Ling Lim)

Everything on screen is fictional. Do not type real names, phone numbers or
medical details.

## Before the demo

1. Open the site once and sign in, so the App Service is awake.
2. If the database has paused, the sign-in page will wake it; wait about a
   minute before the timed steps.
3. Keep the site open in one browser window; use a private window for the second
   sign-in so the two sessions do not share cookies.

## 1. The visitor experience (30 seconds)

1. Open the home address. Point out the login page: large fields, "Log in with
   Singpass (mockup)" and a clear "Sign in" button.
2. Open the language panel. Switch to Chinese, then back. Say the whole site
   follows the visitor's chosen language and remembers it on their device.
3. Show the text-size, high-contrast and dark-mode controls.

## 2. The administrator manages activities (90 seconds)

1. Sign in as `admin`.
2. Open **Admin → Manage activities**. Show the list of activities with how many
   places are booked.
3. Drag one activity card above another and save. Say the order is what seniors
   see on the activities page.
4. Open **Care requests**. Show a request move from Submitted to In progress to
   Completed. Say the senior sees the new status on their own page.

## 3. The senior's day (2 minutes)

1. In a private window, sign in as `mei.lim`. The home page shows her own next
   bookings and next reminder.
2. Open **Find activities**. Point out the place counts and the full activity.
3. Book an activity. It appears under **My bookings**. Cancel it, then book it
   again to show the place is freed and reused.
4. Open **Ask for help**. Choose a type, write a short message and send it.
   Show it listed as Submitted. (If following the admin demo, cancel and resend
   so there is something fresh for the admin to update.)
5. Open **Reminders** and mark one as seen.

## 4. The two roles together (60 seconds)

1. Back in the `admin` window, open **Care requests** and move Mei Ling's new
   request to In progress, then Completed.
2. In Mei Ling's window, reload **Ask for help** and show the status changed.
3. Say the change and who made it are written to the audit trail.

## 5. Closing points (30 seconds)

- Terraform created the hosting, and Azure DevOps tests, plans and deploys every
  change only after a group member approves it.
- The database stores the data; passwords are hashed and the session key lives
  in Key Vault, not in the code.
- Costs are about USD 0 a month on the free tiers; the trade-offs are a slow
  first page after sleep and a database that wakes in about a minute.

## Notes

- The language panel on the signed-in pages depends on pull request #71. If it
  has not been merged by the demo day, show the language switch on the login and
  home pages only.
- The audit trail has no screen yet; it is read with the database query editor,
  not shown in this demo.
