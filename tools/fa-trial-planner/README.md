# FA Trial Planner — source

The whole app is one self-contained page: `index.html`. It is deployed to
https://fa-trial-planner.pages.dev (Cloudflare Pages). Pushing a change to this folder on main deploys it
automatically through `.github/workflows/deploy-fa-trial-planner.yml`, once the
repository secret `CLOUDFLARE_API_TOKEN` is set.

The simulator engine and its 21 built-in statistical checks are unchanged from
v0.3.0; only the page design (Dhruva planet theme) differs.
