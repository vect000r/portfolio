# Portfolio

A personal portfolio with a blog and an admin panel. One FastAPI app serves a React front end and keeps everything in SQLite on a single Fly.io machine.

## Run it locally

You need [uv](https://docs.astral.sh/uv/), Python 3.13 and Node 24.

```sh
cd server
export PORTFOLIO_DATA_DIR="$PWD/.data"
export PORTFOLIO_SECRET_KEY="$(openssl rand -base64 32)"
export PORTFOLIO_TOTP_KEY="$(openssl rand -base64 32)"
uv sync
uv run uvicorn portfolio.app:create_app --factory --reload
```

In a second terminal:

```sh
cd web
npm ci
npm run dev
```

The admin sign-in uses secure cookies, so use it over HTTPS or on `localhost`.

## Checks

```sh
cd server && uv run ruff check . && uv run ruff format --check . && uv run pytest
cd web && npm run lint && npm test && npm run build
```

## Set up the site

Start the app once so the database exists, then run these with the same settings as the server. Locally, run them as `uv run python -m portfolio ...` inside `server`. On Fly, open a shell with `fly ssh console`; the `portfolio` command there already runs as the app user with the right Python.

```sh
portfolio admin create
portfolio admin totp-enrol
portfolio seed demo
```

`seed demo` fills an empty site with clearly marked demo content. `seed purge-demo` removes whatever you have not edited.

Other admin commands: `reset-password`, `reset-totp` and `unlock`.

## Deploy

A push to `main` deploys to Fly.io through GitHub Actions. Before the first deploy:

```sh
fly apps create vect000r
fly volumes create data --size 1 --region fra
fly secrets set PORTFOLIO_SECRET_KEY=... PORTFOLIO_TOTP_KEY=...
```

Add `FLY_API_TOKEN` as a repository secret. `PORTFOLIO_CONTACT_EMAIL` is optional. `PORTFOLIO_PUBLIC_ORIGIN` in `fly.toml` is the site address used for link previews and admin sign-in, so change it if you move to your own domain.

The database is migrated when the app starts, after a backup to `/data/backups`.

## Licence

The code is under the [MIT licence](LICENSE). The site content (text, photos and posts) is all rights reserved. Magic UI components keep [their own licence](web/src/components/magicui/LICENSE.md).
