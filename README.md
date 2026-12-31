# kyburz.dev

My homepage: a short intro, research interests and a status page for my side
projects. The numbers on the project cards are real and refresh once a day.

## How it works

```
Jarvis CronJob (daily, k-lab: apps/kyburz-home)
  collector.py ── GitHub, Artifact Publisher, Strava, Argo CD, Tautulli
      │ writes stats.json (14 weeks of history, statuses, pet mood)
      ▼
  render.py (this repo, run with an empty environment)
      │ site/template.html + site/projects.json + stats.json
      ▼
  kyburz-home volume ── nginx ── kyburz.dev
```

- `site/template.html` has the page, its layout and the pictures. Markers like
  `<!--@project homelab-->` show where `render.py` fills in numbers.
- `site/theme.css` is the K Lab design system, copied as it is from
  `design/dist/theme.css` in `ni3do/k-lab`. Never edit the copy. The page has
  no colours or fonts of its own.
- `site/projects.json` has the facts that don't change daily: names,
  descriptions, links, and which numbers a selected project shows. A project
  without a marker in the template is listed under **More projects**.
- `data/stats.json` is a real snapshot. It seeds the collector's history and
  is what you preview locally.
- `site/images/` holds the mascot moods and screenshots. Those that end in
  `-light` and `-dark` follow the visitor's device.

## Taking the screenshots again

- **Second brain:** open a copy of the vault in Obsidian, show the graph with
  the filter `path:wiki/` and the text fade at its maximum, so no label is
  readable. Take one picture in each colour scheme, on the theme's `--surface`.
- **Kymono:** `products/kymono/apps/apple/scripts/preview-ui.sh` in k-lab runs
  the app with fictional data. Set `KYMONO_PREVIEW_APPEARANCE` to Light or Dark.

## Statuses

| Status | Rule |
| --- | --- |
| Shipping | commits in the last 14 days |
| Running | in use, or changed within 90 days |
| Hibernating | no changes for 90 to 180 days |
| Archived | no changes for more than 180 days |

Projects driven by use (homelab, training, second brain, recipes) never show
Shipping. The pet's mood: worried when a source or an Argo CD app is
unhealthy, energetic after a big week (40+ commits or 6+ training hours),
sleepy after a quiet one.

## Privacy

Training is published as hours per week and per sport only: no dates, routes
or single activities. The homelab is published as counts only: no hostnames,
addresses or app inventory beyond the list on the page. No work data.

Visits are counted with our own Umami (`apps/umami` in k-lab), without cookies.
"Visit statistics" in the footer shows what is recorded and lets visitors opt out.

## Preview and test

```
python3 render.py --stats data/stats.json --out dist
python3 -m http.server -d dist 8000
python3 -m unittest discover -s tests -v
```

Python 3.11+, standard library only.

## Deploying a design change

The Jarvis job downloads this repository at the ref set in k-lab
(`SITE_REF`, default `main`) and renders it on its next run. Merge to `main`
and either wait for the daily run or start one by hand:

```
kubectl -n jarvis-apps create job --from=cronjob/kyburz-home-collector kyburz-home-manual
```
