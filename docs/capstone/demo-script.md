# SilverCare SG — demo script

Aligned to `SilverCare_SG_Capstone_10_Slides.pptx`, slide 10 ("Live
demonstration script"). Run the demo on the live site at
<https://app-silvercare-6u6bnx.azurewebsites.net>. The accounts come from
`app/silvercare/demo_data.py`; the owner set their passwords when running
`seed_demo.py`, so ask the owner for them. They are not stored here.

- Coordinator / administrator: `admin`
- Senior: `mei.lim` (Mei Ling Lim)

Everything on screen is fictional. Do not type real names, phone numbers or
medical details.

## Before the demo

1. Open the site and sign in once, so the App Service is awake.
2. If the database has paused, the sign-in page wakes it; wait about a minute.
3. Use a normal browser window for `admin` and a private window for `mei.lim`,
   so the two sessions do not share the same cookie.
4. The ten demo activities are dated 15-27 Feb 2027, so show those dates when
   booking an activity.

## The six slide steps

### 1. Senior signs in and views the service tiles

1. Open the home address. The login page shows large fields and "Log in with
   Singpass (mockup)".
2. Sign in as `mei.lim`.
3. Show the home page: her own next bookings and next reminder, and the tiles
   below them. Present the tiles as the service choices.

Slide note: the deck shows six tiles (Activities, Home Care, Medication,
Transport, Stay Active, Get Help). The built home has five tiles — My plans,
Find activities, My caregivers (marked "Coming soon"), Medication plan and Get
help. Transport and Stay Active are not built. Show the built tiles and use the
slide only for the full six-service vision.

### 2. Senior books a community activity

1. Open **Find activities**. Point out the place counts and the full activity.
   Switch the language once and note that the activity titles and places follow
   the chosen language.
2. Book an activity. It then appears under **My bookings**.

### 3. Senior submits a home-care request

1. Open **Get help** (the built name for the slide's "Home Care").
2. Choose a type, write a short message and send it. It is listed as Submitted.

### 4. Coordinator signs in and updates its status

1. In the `admin` window, sign in as `admin`.
2. Open **Care requests** and move Mei Ling's request from Submitted to In
   progress, then to Completed.

### 5. Senior sees the updated booking / request

1. In Mei Ling's window, reload **Ask for help** and show the status is now
   Completed.
2. Open **My bookings** and show the booked activity is still listed — the
   persistent record.

### 6. Show database persistence and CI/CD evidence

Persistence:

1. Sign out and sign back in as `mei.lim`; the booking and the request are
   still there.
2. Optionally open the Azure SQL query editor and run a read-only query over
   the `activities` or `bookings` table to show the rows.

CI/CD:

1. Open Azure DevOps Repos and show the pull requests (for example #89 and #90)
   with their checks.
2. Open Pipelines and show a completed run: checks and image build, image push,
   Terraform plan, approval, deploy and health check.
3. In the Azure portal open the Container Registry, then **Services >
   Repositories > silvercare**, and show the image tagged with the commit. Open
   the web app's **Deployment Center** and show it running that same tag.
4. Say the pipeline signs in with workload identity federation, so no secret is
   stored, and the site pulls its image with its managed identity.

## Slide vs live reconciliation (say this if asked)

- Slide 5 shows Azure Database for PostgreSQL; the build uses the Azure SQL
  Database free serverless offer. Same persistence story, different managed
  database.
- Slide 8 shows GitHub Actions, Docker and a staging slot; the build uses Azure
  DevOps Repos and Pipelines with Terraform, pull-request checks, a plan that a
  group member approves, and the site runs as a Docker image stored in Azure
  Container Registry. There is no staging slot: the free plan does not have one.
- Slide 4 mentions a caregiver role and transport; the MVP has Senior and
  Administrator only, and no transport flow yet.
- Slide 10 says "views six service tiles"; the built home has five tiles (see
  step 1).

## Closing points

- Terraform created the hosting; Azure DevOps tests, plans and deploys only
  after a group member approves.
- Passwords are hashed, the session key is in Key Vault, and the website's
  database role is limited by `grants.sql`.
- Costs are about USD 5 a month: the app and database run on free tiers, and
  the Container Registry is the only paid resource. The trade-offs are a slow
  first page after sleep and a database that wakes in about a minute.

## Notes

- Activity titles and places follow the chosen language on Home, Find
  Activities and My Plan (pull request #90). The wording is a first draft and
  is being checked by a native speaker; the review is tracked on the board.
- The audit trail has no screen yet; it is read with the database query editor,
  not shown in this demo.
