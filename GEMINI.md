# Project instructions — World Animation Generator

## Hard constraints
- Generate artwork and animation procedurally with Python/Blender/FFmpeg. Do not use AI image/video generation or paid APIs.
- Preserve rabbit_v11.py, flower_v11.py, reference_art.py, the proven whale tutorial, and the current scheduled rendering/publishing workflows unless a separately reviewed change explicitly requires otherwise.
- The established drawing tutorial standard is simple_tutorial.py: natural Bézier artwork, visible staged drawing, full colouring, a completed-art hold, subject-appropriate animation, 1080x1920 at 30fps. Do not silently replace it with the experimental polygon renderers.
- Race animation is a separate experimental 3D renderer until a human visually approves its result. It must not be added to the daily publishing schedule or Buffer queue automatically.
- Do not post to TikTok, queue Buffer content, change secrets, or enable automatic publishing as part of preview/testing.
- Keep all secrets in GitHub Actions Secrets; never print, copy into files, or log secret values.
- Do not delete working assets or workflows. Use isolated branches and reviewable commits.

## Race quality target
- Original sports/supercars (not vans/buses), distinct paint and body details, a proper circuit with a checkered start/finish, trackside world detail, non-overlapping vehicles, visible overtaking/acceleration, and a satisfying finish.
- Target master: vertical 1080x1920, 60fps, 60–90 seconds, smooth motion, polished materials, lighting and shadows, engine/tyre audio only when original/licensed assets are available.
- Use a quick low-resolution cloud preview first. Inspect frames/video before spending time on the full master.
- Technical validation (codec, dimensions, frame rate, duration, decodability) does not prove artistic quality. Record visual review separately.

## Development workflow
- Read existing source and Actions workflows before changes.
- Use free/open-source tools; minimize local processing because the development laptop has limited RAM. Prefer GitHub Actions cloud rendering.
- Cache dependencies where practical. Keep rendering deterministic and seeded.
- Preserve history-based duplicate prevention. Never publish a previously used design as a new one.
- Test one still/short preview first, inspect it, then render the full master only after the preview is approved.
- Keep the three-per-day schedule unchanged unless explicitly asked to change it.
- Commit only project-specific changes on the feature branch. Do not merge into main or activate publishing without explicit approval.
