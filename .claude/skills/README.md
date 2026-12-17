# MiniMax H3 on Kaggle: skills pack

Two Claude Code skills (copy the folders into `.claude/skills/` of a project, or `~/.claude/skills/` for all projects):

- `minimax-kaggle-setup/` - install and run MiniMax H3 Turbo on a user's Kaggle account (2xT4), ntfy monitoring, live dashboard, kill switch, usage log, output download.
- `minimax-fast-video/` - fast production settings: resolutions/timings, shots.json, prompt recipe, reference images, Arabic dialogue routine (variants + check), ffmpeg assembly.

Trigger phrases: "setup kaggle", "install minimax on my Kaggle" (setup); any AI video clip / shot list job (fast-video).
Placeholders: replace `<USER>` (Kaggle/GitHub user) and the ntfy topic (generated randomly by push_notebook.py, saved to ./.minimax_topic; keep it private).
Status: parts tested on one account (push, run, monitor, download, dashboard, usage log, dialogue takes). Not yet tested end to end: fresh-account setup, the kill switch, Egyptian-accent Arabic pronunciation (open problem, see minimax-fast-video/SKILL.md).
