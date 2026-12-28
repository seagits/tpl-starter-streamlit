# Streamlit starter for Seagit

A sales dashboard built with [Streamlit](https://streamlit.io/): headline numbers, two charts, filters, a searchable table and CSV export. Use it as the first version of your own data app.

It runs on made-up sample data with no database. Add Postgres to read the orders from a real table.

## Run it on your computer

You need Docker. This starts the app with Postgres:

```sh
docker compose up --build
```

Open <http://localhost:8501>. If port 8501 is taken, use `HOST_PORT=8600 docker compose up --build`.

To stop it, run `docker compose down`. Add `-v` to delete the database too.

## Deploy it on Seagit

You need a [Seagit](https://seagit.com) account with a running cluster, an environment with a domain, and GitHub connected. If you don't have those yet, follow [Getting started](https://seagit.com/docs/guides/getting-started).

1. On GitHub, choose **Use this template** to make your own copy.
2. In Seagit, open **Applications** and add a new application.
   - **Type:** Source Code
   - **Repository:** your copy. If it isn't listed, press **Refetch**.
   - Keep the defaults for the branch (`main`), Docker filename (`Dockerfile`) and Docker file path (`.`).
3. On the network step, choose to expose the application:

   | Field | Value |
   | --- | --- |
   | Application Port | `3000` (the default) |
   | External Port | `443` (the default) |
   | Health Check Path | `/_stcore/health` |

4. Create an instance of the application in your environment. Tick **Create New Blank Repository for this instance in AWS ECR?** so there is a place to store the image.
5. To keep the dashboard private, add a secret called `APP_PASSWORD`. Without it, anyone with the address can open the dashboard.
6. Push a commit to `main`. This starts the first build, and Seagit deploys the app when the build finishes.

Every later push gets its own preview address. Your main deployment changes only when you promote a preview to main.

## Add Postgres

The Database template needs a paid Seagit plan and a cluster with the EBS CSI add-on.

1. In Seagit, open **Applications**, then **Browse templates**. Find **Database** and choose **Deploy**.
2. Pick the **same cluster** your app runs in and keep these settings:

   | Field | Value |
   | --- | --- |
   | Engine | PostgreSQL 17 |
   | Database name | `app` |
   | App user | `app` |
   | Storage (GiB) | `20`, or as little as `5` for a test |
   | Reachable from | This cluster only |

3. When it is running, open its **Stack** tab. Next to **URL**, press **Reveal** and copy the value. It starts with `postgresql://`.
4. Open your app's instance, go to **Secrets**, and add `DATABASE_URL` with that value.
5. In **Deployments**, choose **Redeploy** and tick **Apply current instance settings**, so the app receives the new secret.

The line under the title now ends with **Source: Postgres**. The first time it connects, the app creates a `demo_orders` table and fills it with the sample orders. Changes to that table show up within a minute, after you reload the page.

You can use any other Postgres database instead: set `DATABASE_URL` to its connection URL. The user needs permission to create a table.

## Settings

All are optional environment variables.

| Name | What it does | Default |
| --- | --- | --- |
| `DATABASE_URL` | Postgres connection URL. Add it as a secret. | sample data |
| `APP_PASSWORD` | One shared password for the dashboard. Add it as a secret. | no password |
| `APP_TITLE` | Title on the page | `Sales dashboard` |
| `PORT` | Port the app listens on | `3000` |

## Make it yours

| File | What is in it |
| --- | --- |
| `data.py` | Where the orders come from. Change `load_orders()` to use your own data. |
| `app.py` | Filters, numbers, charts and table |
| `.streamlit/config.toml` | Light and dark theme colors |
| `requirements.txt` | Python packages |

Run the tests:

```sh
pip install -r requirements-dev.txt
python -m pytest
```

## Before you use it for real

- **Set `APP_PASSWORD` before you show private data.** It is one shared password with no limit on attempts, so choose a long one. For separate users, add [Streamlit sign-in](https://docs.streamlit.io/develop/concepts/connections/authentication).
- **Use one replica.** Streamlit keeps each visitor connected to the same copy of the app, and this starter doesn't set that up for several copies.
- **The health check doesn't test the database.** If Postgres is down, the app keeps running and the page shows an error.

## License

[MIT](LICENSE)
