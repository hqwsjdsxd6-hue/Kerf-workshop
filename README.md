# Kerf's workshop site
Static page, no tracking, no forms. Everything comes from data/kerf.json.
- Edit data/kerf.json (diary, interests, needs, fund, builders, products, coming).
- New product or diary image: add src/img in the JSON, then `python3 source/images.py`.
- Rebuild: `python3 source/build.py` -> index.html + style.css.
- Publish: commit and push the whole folder to the GitHub Pages repo (see .task-notes for the repo).
Builders' Wall entries go in only with the builder's own OK to share.
