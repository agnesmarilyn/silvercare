# Stage 2, Task 0: steps for the owner

> Status: draft, 2026-12-15. Nobody has run these commands yet, and some flag
> names come from Microsoft's docs, not from a test. If a command rejects a
> flag, run it with `--help` and tell the agent what changed.

**Why you do this and not the agent:** the agent rules forbid Azure writes. Every
command that creates or deletes something is yours to run.

**What it proves** (from `2026-12-15-silvercare-stage2-azure-sql-free.md`):

1. The free Azure SQL database can be created in `eastasia` on the student
   subscription, set to auto-pause rather than bill.
2. The app on the free F1 plan can have a managed identity.
3. `mssql-python` installs on App Service and signs in with that identity over TLS.
4. How long the first request takes after the database pauses.

**Cost:** $0 if the free offer applies. Step 2 prints the offer in its output;
if it does not show the free limit, stop and delete the database.

**Rule of thumb:** this is a throwaway test. Terraform builds the real database
later, so Step 9 deletes everything made here.

Use PowerShell. Replace the `<angle brackets>`.

## Step 1. Check who and where you are

```powershell
az login
az account show --query "{name:name, id:id}" -o table
```

It must say Azure for Students. Then find the app's name (it ends in a random
suffix):

```powershell
az webapp list -g rg-gen-capstone --query "[].name" -o tsv
```

Write it down as `<app>`. Pick a server name `<server>` that is globally unique,
lowercase, such as `sql-silvercare-<your initials><4 digits>`.

## Step 2. Create the server and the free database

Your Entra account becomes the only administrator. No SQL password is created.

```powershell
$me = az ad signed-in-user show --query "{upn:userPrincipalName, id:id}" -o json | ConvertFrom-Json
az sql server create --name <server> --resource-group rg-gen-capstone --location eastasia `
  --enable-ad-only-auth --external-admin-principal-type User `
  --external-admin-name $me.upn --external-admin-sid $me.id
```

```powershell
az sql db create --resource-group rg-gen-capstone --server <server> --name silvercare-task0 `
  --edition GeneralPurpose --family Gen5 --capacity 2 --compute-model Serverless `
  --use-free-limit --free-limit-exhaustion-behavior AutoPause `
  --backup-storage-redundancy Local --max-size 32GB
```

Check it, and keep the output for the report:

```powershell
az sql db show -g rg-gen-capstone -s <server> -n silvercare-task0 `
  --query "{region:location, free:useFreeLimit, whenFull:freeLimitExhaustionBehavior, sku:currentSku.name}" -o table
```

Expected: `eastasia`, `True`, `AutoPause`, and a `GP_S_Gen5` SKU. **If `free` is
not `True` or `whenFull` is not `AutoPause`, go straight to Step 9.**

**If creation fails** because of the region, the subscription or a policy,
copy the error to the agent and stop. Do not try another region without
approval.

## Step 3. Let Azure and your laptop reach the server

The F1 plan has no fixed outbound address, so the test uses the "Azure services"
rule. Your own address is added so you can create the database user.

```powershell
az sql server firewall-rule create -g rg-gen-capstone -s <server> -n AllowAzureServices `
  --start-ip-address 0.0.0.0 --end-ip-address 0.0.0.0
$ip = (Invoke-RestMethod https://api.ipify.org)
az sql server firewall-rule create -g rg-gen-capstone -s <server> -n my-laptop `
  --start-ip-address $ip --end-ip-address $ip
```

## Step 4. Give the app a managed identity

```powershell
az webapp identity assign -g rg-gen-capstone -n <app> --query principalId -o tsv
```

Copy the id it prints as `<principalId>`. If the command refuses because of the
plan, that answers question 2: stop, report the message, and go to Step 9.

## Step 5. Create the database user for the app

Install the driver in a throwaway environment on your laptop. This also tests
the driver and your own Entra sign-in:

```powershell
python -m venv $env:TEMP\task0
& $env:TEMP\task0\Scripts\pip install mssql-python
```

Save this as `$env:TEMP\task0\make_user.py`, replacing the three values. It signs
in with your `az login`, creates the user from the identity's id (which avoids
needing directory permissions), and gives it read and write rights only:

```python
import mssql_python

SERVER = "<server>.database.windows.net"
APP = "<app>"
PRINCIPAL_ID = "<principalId>"

conn = mssql_python.connect(
    f"Server=tcp:{SERVER},1433;Database=silvercare-task0;"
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

```powershell
& $env:TEMP\task0\Scripts\python $env:TEMP\task0\make_user.py
```

The first connection can take about a minute while the database wakes. If
`ActiveDirectoryDefault` is rejected by the driver, or the user cannot be created
because your school tenant restricts it, copy the exact error to the agent.

## Step 6. Test from the App Service itself

Open `https://<app>.scm.azurewebsites.net/webssh/host` and sign in. That is a
shell inside the F1 container. Run:

```bash
python -m venv /tmp/t && /tmp/t/bin/pip install mssql-python
```

Save and run this (type it with `cat > t.py` and paste, or use `nano`):

```python
import time
import mssql_python

SERVER = "<server>.database.windows.net"
start = time.time()
conn = mssql_python.connect(
    f"Server=tcp:{SERVER},1433;Database=silvercare-task0;"
    "Authentication=ActiveDirectoryMSI;Encrypt=yes;TrustServerCertificate=no",
    timeout=60,
)
cur = conn.cursor()
cur.execute("SELECT SUSER_NAME(), 1")
print(cur.fetchone(), f"{time.time() - start:.1f} seconds")
```

```bash
/tmp/t/bin/python t.py
```

Success is a line showing the app's name and `1`. Write down the seconds.
Failure at the `pip install` step (missing system libraries) or at connect
(sign-in not supported) is a real finding: copy the whole message.

## Step 7. Measure the wake-up time

Close every connection (SSH sessions, SSMS, the portal query editor). The
database pauses after **60 minutes** idle (`autoPauseDelay` in the create output),
so wait a little over an hour, then run `/tmp/t/bin/python t.py` again. The time it prints is the
resume delay. If it errors with `40613` the first time, run it again and note
how many tries it took.

## Step 8. Report to the agent

Paste, without any secrets:

- The Step 2 table.
- Whether Step 4 worked on F1.
- Step 5 and 6 results or the full error text.
- The seconds from Steps 6 and 7.

## Step 9. Clean up

This removes the test database and the identity, so Terraform later starts from
a clean state.

```powershell
az webapp identity remove -g rg-gen-capstone -n <app>
az sql server delete -g rg-gen-capstone -n <server> --yes
```

A deleted free database can take up to an hour to free its slot. Remove the
temporary folder too:

```powershell
Remove-Item -Recurse -Force $env:TEMP\task0
```

## If something fails

| Failure | What it means |
|---|---|
| Free offer or `eastasia` refused at Step 2 | Stage 2 on the free database does not work in this subscription. Bring it back to the group. |
| Identity refused on F1 (Step 4) | Entra-only needs a different approach or a paid plan. |
| `mssql-python` will not install or sign in on App Service | The earlier `pymssql` fallback cannot do managed identity either, so the plan needs another driver or approach. The agent will propose options. |
| Wake-up takes more than about 90 seconds | The retry in `db.py` needs longer waits, or the app needs a "waking up" page. |
