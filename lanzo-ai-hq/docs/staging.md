# Staging database: step by step (works from an iPhone)

Staging is a **separate** Supabase project. Your existing project is never touched. Every staging
command checks that the connection string belongs to the staging project, and refuses if it is
your production project.

You need:
- The Supabase dashboard in Safari (supabase.com/dashboard).
- GitHub in Safari (Codespaces secrets).
- A codespace for this branch. `docs/setup.md` explains how to open one.

## 1. Create the staging project (and check the cost first)

1. Supabase dashboard > **New project**. Choose your organization, name it `lanzo-hq-staging`,
   choose the same region as your existing project, and press **Generate a password**. Save that
   password in your password manager. **Don't paste it into chat.**
2. **Check the cost before you press Create:**
   - On the **Free** plan, Supabase allows 2 active free projects. If the new one fits, it costs $0.
     If you already have 2, the dashboard will not let you create it. Stop there and tell me.
   - On the **Pro** plan, every extra project adds compute (about $10/month for the smallest size).
     The dashboard shows this before you confirm. **Stop and tell me the amount. Don't create it
     until you approve that cost.**
3. Wait until the project shows "Healthy".

## 2. Collect four values (copy them straight into GitHub, never into chat)

| Secret name | Where to find it |
|---|---|
| `STAGING_PROJECT_REF` | Staging project > Project Settings > General > **Project ID** (20 letters) |
| `PRODUCTION_PROJECT_REF` | Your **existing** project > Project Settings > General > Project ID |
| `STAGING_DATABASE_URL` | Staging project > **Connect** (top bar) > **Session pooler** > URI. Replace `[YOUR-PASSWORD]`, **brackets included**, with the password from step 1. Type the password as it is: symbols such as `#` `/` `?` `@` are handled for you |
| `STAGING_DB_CA_CERT` (optional, recommended) | Staging project > Database settings > SSL Configuration > **Download certificate**, then paste the file's text |

Use the **Session pooler**, not "Direct connection". The direct address is IPv6-only, and
Codespaces cannot reach it.

## 3. Save them as Codespaces secrets

github.com > your picture > **Settings** > **Codespaces** > **New secret**. For each secret:
1. Enter the name exactly as written above.
2. Paste the value.
3. Under "Repository access", choose `lanzofocus-cmd/lanzofocusjr`.

If a codespace is already open, GitHub offers to **reload** it so it picks up the new secrets.
Accept that. Otherwise, stop and start the codespace.

## 4. Run the staging steps in the codespace terminal

In the codespace (VS Code in Safari): menu ☰ > Terminal > New Terminal, then:

```bash
cd lanzo-ai-hq
git pull
npm ci                     # installs the new database driver
npm run staging:check      # read-only: shows the project ref it reached and what is applied
npm run staging:migrate    # shows the 4 pending migrations; type the staging ref to apply them
npm run staging:test       # 37 security checks (RLS, roles, functions); rolled back afterwards
npm run staging:smoke      # the app's data layer against staging (adds the demo company there)
```

Each command prints `Target: staging project <ref>` first. If it says **Refusing**, nothing was
changed. That message means a secret points at the wrong project.

If it says **Stopped**, nothing was changed either; the message says what to fix, in plain words,
and never shows your password:

| Message starts with | What to do |
|---|---|
| `STAGING_PROJECT_REF equals PRODUCTION_PROJECT_REF` | One of the two ID secrets holds the wrong ID. Re-enter both (each project's Project ID). |
| `STAGING_DATABASE_URL is not a Supabase connection string` | The rest of the message names the problem (for example "it is a web address"). Copy the Session pooler link again and save it. |
| `... still has the placeholder` / `... starts with [ or ends with ]` | Replace `[YOUR-PASSWORD]` completely, brackets too, with the password. |
| `The database password ... was not accepted` | Reset the staging database password in Supabase (Database > Settings), using only letters and numbers, and save the link again with it. |
| `The database did not answer` | Open the staging project in Supabase; if it says **Paused**, click **Restore**. |

After changing a secret, restart the codespace (or GitHub's **reload**) so the terminal sees it.

## 5. Use the app on the staging database

```bash
bash scripts/codespace-start.sh --staging   # restart the app on staging
bash scripts/codespace-start.sh --local     # back to the local store
```

Open the port 3000 link and sign in. The first sign-in on a new database uses the setup
credential (`HQ_BOOTSTRAP_PASSWORD`), then asks you to set your own password. That password is
stored, hashed, in the staging database's `hq_auth_state` table.

To check that data persists, create a task, then run `bash scripts/codespace-start.sh --staging`
again. The task is still there.

## What these steps never do

- They never use your existing project. Every command refuses its project ref.
- They never call the Anthropic API or spend credits. The app is started without
  `HQ_AI_EXECUTION` or `ANTHROPIC_API_KEY`, and no worker runs.
- They never print the connection string or the password.
- `staging:test` writes nothing. It runs inside one transaction that is always rolled back.
