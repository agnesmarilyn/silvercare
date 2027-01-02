# Stage 2 database: what the owner does

The Terraform in `infra/sql.tf` creates a free Azure SQL server and database.
Two things in it need a person: telling the pipeline who administers the
database, and letting the website sign in to it. Do them in this order.

## 1. Before merging: add two pipeline variables

They name a person, so they are not in the repository. Without them the Plan
stage on `main` stops with a message asking for them, and no deployment runs.

1. Find your values (the sign-in name and the object ID):

```powershell
az ad signed-in-user show --query "{login:userPrincipalName, objectId:id}" -o table
```

2. In Azure DevOps: **Pipelines > the pipeline > Edit > Variables > New variable**.
   Add `SQL_ADMIN_LOGIN` (the login) and `SQL_ADMIN_OBJECT_ID` (the object ID).
   They are not secrets, so leave "Keep this value secret" off.

The person named becomes the only database administrator. No SQL password is
created: sign-in is Microsoft Entra only.

## 2. What the first plan shows

Expect these, and only these, in the first plan after the merge:

- **Add:** the SQL server, the free database, the "Azure services" firewall rule.
- **Change:** the web app gets three settings (`SILVERCARE_SQL_SERVER`,
  `SILVERCARE_SQL_DATABASE`, `SILVERCARE_SQL_AUTH`).
- **Change:** the web app gets its system-assigned identity back. On
  2026-12-15 it was removed by hand while testing, so Terraform sees it as
  missing. This creates a **new** identity, with a new ID.
- **Destroy:** none. If the plan shows any destroy, stop and ask.

The database costs nothing: `useFreeLimit` is on and it pauses when the free
monthly allowance runs out. Check that the plan says `useFreeLimit = true` and
`freeLimitExhaustionBehavior = "AutoPause"` before approving.

## 3. After the apply: let the website sign in

The pipeline prints the outputs. You need `sql_server_name`,
`sql_database_name` and `app_principal_id`.

1. Allow your own computer through the firewall for a short time:

```powershell
$ip = (Invoke-RestMethod https://api.ipify.org); az sql server firewall-rule create -g rg-gen-capstone -s <sql_server_name> -n owner-laptop --start-ip-address $ip --end-ip-address $ip
```

2. Create the website's database user, as the administrator. This needs the
   `mssql-python` package (`pip install mssql-python` in a throwaway virtual
   environment). It signs in with your `az login`:

```python
import mssql_python

SERVER = "<sql_server_name>.database.windows.net"
APP = "<app_name>"
PRINCIPAL_ID = "<app_principal_id>"

conn = mssql_python.connect(
    f"Server=tcp:{SERVER},1433;Database=silvercare;"
    "Authentication=ActiveDirectoryDefault;Encrypt=yes;TrustServerCertificate=no",
    timeout=60,
)
cur = conn.cursor()
cur.execute(f"CREATE USER [{APP}] FROM EXTERNAL PROVIDER WITH OBJECT_ID='{PRINCIPAL_ID}'")
cur.execute(f"ALTER ROLE db_datareader ADD MEMBER [{APP}]")
cur.execute(f"ALTER ROLE db_datawriter ADD MEMBER [{APP}]")
conn.commit()
print("user created")
```

3. Fill the database with demo data (needs the two passwords; see the header of
   `app/seed_demo.py`).
4. Remove the laptop rule when you are done:

```powershell
az sql server firewall-rule delete -g rg-gen-capstone -s <sql_server_name> -n owner-laptop
```

If the web app's identity is ever recreated, its ID changes. Repeat step 2 with
the new ID, and drop the old user first.

## 4. Add the other group members as database owners

Azure SQL allows only one Entra administrator per server, so the pipeline
variables name one person. The others become **database owners** (`db_owner`):
they can create tables, change data and run the seed script, but they are not
server administrators and cannot change firewall or server settings.

Do this once per person, after step 3. The server administrator (the person
named in `SQL_ADMIN_LOGIN`) runs it.

1. Ask the person for their sign-in name and object ID. Neither is secret. They
   find them with:

```powershell
az ad signed-in-user show --query "{login:userPrincipalName, objectId:id}" -o table
```

2. Add a firewall rule for that person's own address while they work (they can
   look it up at `https://api.ipify.org`):

```powershell
az sql server firewall-rule create -g rg-gen-capstone -s <sql_server_name> -n <their-name> --start-ip-address <their-ip> --end-ip-address <their-ip>
```

3. Run this as the administrator, using the same Python snippet as step 3
   (item 2), or the **Query editor** for the database in the Azure portal (sign in with
   your Entra account):

```sql
CREATE USER [<their sign-in name>] FROM EXTERNAL PROVIDER WITH OBJECT_ID='<their object ID>';
ALTER ROLE db_owner ADD MEMBER [<their sign-in name>];
```

   **If the first line is refused**, create the user by name only. This server
   refused the `WITH OBJECT_ID=...` form, so the working form is:

```sql
CREATE USER [<their sign-in name>] FROM EXTERNAL PROVIDER;
ALTER ROLE db_owner ADD MEMBER [<their sign-in name>];
```

   Azure SQL looks the name up in Entra ID itself, so the object ID is not
   needed and step 1 can skip it. The sign-in name must be exactly the
   `userPrincipalName` from step 1.

4. The new owner signs in with their own `az login` (or the portal Query
   editor). Remove their firewall rule when they are done:

```powershell
az sql server firewall-rule delete -g rg-gen-capstone -s <sql_server_name> -n <their-name>
```

These users live inside the database, not in Terraform. If the database is ever
recreated, add them again.

If someone adds or changes a table by hand, make the same change in
`app/silvercare/schema.sql` and the changelog, so a fresh database matches.

## 5. Key Vault for the session key

The website signs its sign-in sessions with a secret key. It lives in Key Vault
(`infra/keyvault.tf`), never in Terraform or the repository. Do these once, one
at a time.

1. Before the pipeline applies the Key Vault change, register the service. The
   pipeline may not do this itself:

```powershell
az provider register --namespace Microsoft.KeyVault --wait
```

2. After the pipeline applies, make a random key and store it. The key never
   appears on screen:

```powershell
$key = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 64 | ForEach-Object { [char]$_ }); az keyvault secret set --vault-name <key_vault_name> --name session-key --value $key --query id -o tsv; Remove-Variable key
```

3. Make Azure look the key up again. The first lookup happens during the apply,
   before the key exists, and Azure remembers that failure; a restart does not
   clear it. Save this into a file named `kvref.json` (replace `<key_vault_name>`):

```json
{
  "SILVERCARE_SECRET_KEY": "@Microsoft.KeyVault(SecretUri=https://<key_vault_name>.vault.azure.net/secrets/session-key/)"
}
```

   Then re-save the setting from the file. Do not type the value on the command
   line: the parentheses break `az` on Windows.

```powershell
az webapp config appsettings set -g rg-gen-capstone -n <app_name> --settings "@kvref.json" -o none
```

4. Check it. The status should say `Resolved`:

```powershell
az rest --method get --uri "https://management.azure.com/subscriptions/<subscription_id>/resourceGroups/rg-gen-capstone/providers/Microsoft.Web/sites/<app_name>/config/configreferences/appsettings/SILVERCARE_SECRET_KEY?api-version=2023-12-01" --query "properties.status" -o tsv
```

To rotate the key, repeat steps 2 and 3. Everyone is signed out when it
changes.

## 6. Narrow what the website may do in the database

At first the website's database user could read and write every table. Now it gets
a role, `silvercare_app` (`app/silvercare/grants.sql`), that allows only what the
code uses: read accounts, add accounts (the code adds only Seniors; SQL Server
cannot limit INSERT to some columns), update the lockout counters, a name, a
password and the session number (the code changes the last three only for Seniors),
and read and add audit events. It cannot delete accounts, change a role or a
username, or change or delete audit events. The administrator does this once, in this order, checking sign-in between steps.

1. Open a temporary firewall rule for your computer (section 3, step 1).
2. Create the role, then put the website in it. This needs `mssql-python` and
   Flask in a throwaway virtual environment, and is run from the `app` folder:

```python
from silvercare import db

conn = db.connect({
    "SILVERCARE_SQL_SERVER": "<sql_server_name>.database.windows.net",
    "SILVERCARE_SQL_DATABASE": "silvercare",
    "SILVERCARE_SQL_AUTH": "ActiveDirectoryDefault",
})
db.apply_grants(conn)
cursor = conn.cursor()
cursor.execute("ALTER ROLE silvercare_app ADD MEMBER [<app_name>]")
conn.commit()
print("role created and website added")
```

3. Check the website still signs in (the audit trail is already protected by now,
   because a DENY beats any other role).
4. Take the website out of the broad roles. Run the same kind of snippet:

```python
cursor.execute("ALTER ROLE db_datareader DROP MEMBER [<app_name>]")
cursor.execute("ALTER ROLE db_datawriter DROP MEMBER [<app_name>]")
conn.commit()
```

5. Check sign-in again, then remove the firewall rule (section 3, step 4).

To undo step 4 if something breaks, add the two roles back with `ADD MEMBER`.

When a new feature needs a table, add its `GRANT` lines to `grants.sql` in the same
change, add the table to `TABLES_IN_USE` in `app/tests/test_grants.py`, and run
`db.apply_grants` again (it is safe to repeat).

## 7. Giving the website a new permission

Each feature adds `GRANT` lines to `grants.sql` and runs them live before it
deploys. The activities page needs `SELECT` on `activities` and `bookings`.
Bookings add `INSERT` on `bookings` and `UPDATE` of its `status` column only
(cancelling keeps the row); `DELETE` is denied. Care requests add `SELECT` and `INSERT` on
`care_requests`, `UPDATE` of `status` and `updated_at` only, and deny `DELETE`.
The account page adds `SELECT`, `INSERT` and `UPDATE` on `senior_details`, and
`UPDATE` of three more columns on `users`. Cancelling an event adds `UPDATE` of
`cancelled_at` and `cancel_reason` on `activities`, and the `messages` table
(`SELECT`, `INSERT`, `UPDATE` of `read_at` only, `DELETE` denied).
Run new lines the same way before the change that needs them deploys.

1. Open the temporary firewall rule (section 3, step 1).
2. From the `app` folder, in a throwaway virtual environment, run
   `db.apply_grants(conn)` with the snippet from section 6, step 2, but without
   the `ALTER ROLE ... ADD MEMBER` line (the website is already a member). If
   `schema.sql` changed too, run `db.apply_schema(conn)` first, because a
   permission cannot name a column that does not exist yet. Both files are safe
   to run again.
3. Remove the firewall rule (section 3, step 4).

## 8. The second database (`silvercare2`)

The first database, `silvercare`, used up its free allowance on 2026-12-22 and is
paused until 2027-01-01. The website has used `silvercare2` since that day. It was set
up on 2026-12-22, so nothing here needs doing again unless another database is added.

**What was done.** The earlier data was copied, not recreated with the demo data script:

1. The administrator restored the backup of `silvercare` from 2026-12-22 07:25 UTC as
   `silvercare-temp`. This works while the free database is paused at its limit, but
   the restored copy cannot be free, so it is billed until it is deleted:

```powershell
az sql db restore -g rg-gen-capstone -s <sql_server_name> -n silvercare --dest-name silvercare-temp --time "2026-12-22T07:25:00" --edition GeneralPurpose --family Gen5 --capacity 1 --compute-model Serverless --min-capacity 0.5 --auto-pause-delay 60 --backup-storage-redundancy Local --zone-redundant false
```

2. The tables, the website's user and its limited role were created in `silvercare2`
   (snippet below).
3. All 408 rows in the 8 tables were copied with their original ID numbers, and every
   row was compared with the backup. Keeping the numbers matters: a sign-in cookie
   holds the account's number, so new numbers could open someone else's account.
4. AndrewL and AgnesT were added as database owners (section 4).
5. Sign-in was checked on the live site, then `silvercare-temp` and the temporary
   firewall rule were deleted.

`silvercare` is kept unchanged. It does not have anything added to `silvercare2` since.

**To set up another empty database,** open a temporary firewall rule (section 3, step 1),
then run this from the `app` folder of an up-to-date `main`, in a virtual environment with
`mssql-python` and Flask. The website never gets the broad `db_datareader` and
`db_datawriter` roles here, so section 6 is not needed:

```python
from silvercare import db

APP = "<app_name>"

conn = db.connect({
    "SILVERCARE_SQL_SERVER": "<sql_server_name>.database.windows.net",
    "SILVERCARE_SQL_DATABASE": "<database_name>",
    "SILVERCARE_SQL_AUTH": "ActiveDirectoryDefault",
})
db.apply_schema(conn)
db.apply_grants(conn)
cursor = conn.cursor()
cursor.execute(f"CREATE USER [{APP}] FROM EXTERNAL PROVIDER")
cursor.execute(f"ALTER ROLE silvercare_app ADD MEMBER [{APP}]")
conn.commit()
print("tables, role and website user created")
```

If it is filled with demo data instead of a copy, accounts get new numbers. Change the
session key first (section 5), or wait 8 hours after the last sign-in.

## Things to know

- Each free database gets 100,000 vCore seconds a month. Awake, ours uses about 40 a
  minute, so that is about 42 hours. One short visit costs about 690, because the
  database stays awake for about 17 minutes afterwards. Do live checks in one
  sitting, and test on your own computer where you can.

- The database pauses soon after the site goes quiet. The Azure setting reads 60
  minutes, but it was seen pausing about 20 to 40 minutes after waking, so
  expect a pause after only a few minutes without visits. The first request afterwards waits
  for it to wake; `app/silvercare/db.py` retries for about two minutes.
- Both databases have `prevent_destroy`, so Terraform will refuse to delete or
  replace them. A person has to decide that.
- The server allows "Azure services" through its firewall because the free plan's
  address is not fixed. Entra-only sign-in and TLS 1.2 are the protection.
- Until section 6 is done, the app's database user can read and write every
  table. Afterwards it has only the permissions in `grants.sql`.
