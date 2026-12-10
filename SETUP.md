# Crafty Productions: stable GitHub profile stats

These replace four broken third-party Vercel image URLs with four SVGs hosted in your own GitHub profile repository.

## Install

1. Open `https://github.com/Craftyoff2/Craftyoff2`.
2. Copy `README.md`, `scripts/generate_stats.py`, `.github/workflows/profile-stats.yml`, and the entire `assets/stats/` folder to matching locations in the `main` branch.
3. Go to **Settings → Actions → General → Workflow permissions** and select **Read and write permissions** if the repository permits it. Save.
4. Open **Actions → Update Profile Stats → Run workflow** on `main`.
5. After the run succeeds, look for a commit named `chore: refresh profile stats [skip ci]`. The README images now reflect the public GitHub account.

The job runs every day at 04:17 UTC; scheduled Actions can be delayed. No personal access token or external account is needed. It uses `secrets.GITHUB_TOKEN` provided by GitHub Actions. You can optionally run it manually anytime.

## Notes / limitations

- The first installation comes with pleasant placeholder cards, so the images are visible even before the workflow runs.
- GraphQL contribution calendar data can depend on account contribution visibility and privacy settings. The workflow fails rather than displaying fabricated numbers if GitHub refuses access.
- Top languages are weighted by **bytes** reported by GitHub's per-repo language API across your public, non-fork owned repos; they do not represent skill proficiency.
- GitHub 'trophies' are actually custom **milestones** (public repos, stars, followers, contributions), not GitHub achievements.
- Private repository data are **not included**. GitHub's public profile/API visibility governs the contribution count.
- The contribution streak card, technology logos and badge providers remain third-party dependencies, but the four broken panels do not.
- GitHub's own README image proxy may cache old images briefly after updates.
- The generated files are plain UTF-8 SVG, and SVGs are safe to display in Markdown. GitHub removes active SVG scripting for security.

If the workflow fails, visit the failed job's logs for details. The script uses no pip dependencies, only Python's standard library.
