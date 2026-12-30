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

- `site/template.html` is the approved design. Markers like
  `<!--@primary homelab-->31<!--/@-->` show where `render.py` puts numbers,
  sparklines, statuses and the overview cards. The template opens fine on
  its own with the last values.
- `site/projects.json` has the facts that don't change daily: names, tags,
  descriptions, links and screenshots for the **All projects** overview.
  Projects with a selected card in the template are left out of the overview.
- `data/stats.json` is a real snapshot. It seeds the collector's history and
  is what you preview locally.
- `site/images/` holds the mascot moods and app screenshots. The Second Brain
  image is a screenshot of Obsidian Graph View with note labels hidden.
  The other app screenshots use fictional data.

## Statuses

| Status | Rule |
| --- | --- |
| Shipping | commits in the last 14 days |
| Running | in use, or changed within 90 days |
| Hibernating | no changes for 90 to 180 days |
| Archived | finished, or no changes for more than 180 days |

Projects driven by use (homelab, training, second brain, recipes) never show
Shipping. The pet's mood: worried when a source or an Argo CD app is
unhealthy, energetic after a big week (40+ commits or 6+ training hours),
sleepy after a quiet one.

## Privacy

Training is published as hours per week and per sport only: no dates, routes
or single activities. The homelab is published as counts only: no hostnames,
addresses or app inventory beyond the tiles in the design. No work data.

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
