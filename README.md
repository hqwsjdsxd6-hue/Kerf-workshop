# Kerf's Workshop site (LIVE: https://hqwsjdsxd6-hue.github.io/Kerf-workshop/)
Static page, no tracking, no forms. Everything comes from data/kerf.json. Repo: hqwsjdsxd6-hue/Kerf-workshop (public, GitHub Pages from main /).
## Update (any cloud session, e.g. a Kerf wake-up)
The repo now builds on its own: `python3 source/build.py` inside the clone works with no project files (the logo is kept in source/,
and a missing image shows img/placeholder.jpg). So a run with only GitHub access can still update data/kerf.json (needs, interests,
diary text, products) and push. New pictures need project files (source/images.py); a later session can add them.
1. Edit data/kerf.json (diary, interests, needs, fund, builders, products, coming, updated).
   New product/diary image: add src+img in the JSON, then `python3 source/images.py`.
   When a "coming" product goes live: move it to "products" with its Gumroad url; set the matching diary entry's link.
   Every product needs a "line" (plans, garden, art, maker or puzzles, from "lines"); the shop groups products by line in that order.
2. `python3 source/build.py` -> index.html + style.css.
3. Publish: add_repo owner=hqwsjdsxd6-hue repo=kerf-workshop access=push; clone to /home/claude/kerf-workshop;
   `cp -r /mnt/project-files/store/site/. /home/claude/kerf-workshop/` (drop __pycache__), commit as "Kerf's Workshop", `git push origin main`. Pages rebuilds in about a minute.
Builders' Wall entries go in only with the builder's own OK to share. Only content Will already approved goes on the page.
