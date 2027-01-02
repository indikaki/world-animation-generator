# World Animation Generator

## Automatic easy drawing + animation

Scheduled videos now use original, recognizable anatomy-inspired cartoon shapes with organic Bézier curves, tapered fins/limbs, gradient shading and highlights. Each tutorial reveals only the visible completed outline and details (hidden attachment edges are omitted) in three clear stages, pauses 3.5 seconds after each, colours the illustration over 14 seconds, holds the complete drawing for 4 seconds, then shows 12 seconds of articulated or flowing motion. The initial six subjects are a whale, snail, turtle, jellyfish, ladybug and octopus. After the first rotation, the engine uses distinct numbered designs with varied proportions and colours. History reserves unique designs before Buffer enqueue. No paid APIs or outside art.

A push to main changing `simple_tutorial.py` triggers a whale preview without publishing. Manual runs can select a subject and explicitly enable the queue option to enqueue a validated, unused design in Buffer. The exact release commit message `Queue upgraded cartoon once` triggers one auto-selected unused design for publishing. Ordinary pushes remain preview-only. The daily three-run schedule and Buffer channel setup remain unchanged; reruns are preview-only to avoid duplicate posts.

The previous detailed reference engine, Rabbit V11, Flower V11 and other manual previews remain available. The animated simple tutorials use the existing 1080x1920, 30 FPS quality gate, with separate checks for visible drawing steps, colouring, study pauses and final motion. Technical checks cannot guarantee artistic quality.

Run `python simple_tutorial.py --topic whale` or omit the topic for the next unused design. Use `--preview` for stills.

## Universal drawing catalog

The shared procedural catalog currently contains 34 reusable subjects across animals, nature, vehicles, household objects, food, weather and space. Run `python world_catalog.py --list` to inspect it, `python world_catalog.py --index 0` to render a specific subject, or `python world_catalog.py --index auto` to select the next unused subject from `world_history.json`. The output is a vertical H.264 MP4 plus a caption and `selected_topic.txt`.

GitHub Actions supports a manual `catalog` preview (publishing remains off unless the queue option is explicitly enabled). Scheduled runs now use the catalog's next unused subject and retain the existing three daily schedule and Buffer queue. This is an extensible procedural library, not yet an unrestricted text-to-any-image generator: a genuinely new subject still needs reusable vector geometry added to the catalog. The automated technical gate checks the video; visual quality still needs sample-by-sample review.

## Custom scene renderer

`scene_renderer.py` renders a user-authored layered scene JSON using the same drawing, colouring, shading and animation phases. Scene points use normalized 0..1 coordinates, so the same design scales to the vertical video canvas. Each part has a name, colour and closed point path; optional keyframes animate individual parts. The JSON is checked by `validate_scene.py` before rendering.

Run locally with `python scene_renderer.py --scene sample_scene.json`. In GitHub Actions, choose the manual `sample` topic for a preview-only butterfly sample. The renderer supports arbitrary designs once their vector parts and animation keyframes are described in scene JSON; it does not yet convert free-form text prompts or photographs into accurate vector artwork automatically.



## Manual Grand Prix race preview

The approved `simple_tutorial.py` engine now includes a manually selectable `race` subject: a three-lane circuit with three original cartoon race cars, staged outline drawing, colour reveal, a completed-art hold, and rolling-wheel / forward-motion animation. Run `python simple_tutorial.py --topic race` to render it. The race subject is intentionally marked manual-preview-only and is excluded from automatic scheduled selection until its rendered output has been visually reviewed and approved. It does not alter the daily schedule or publishing/Buffer queue behaviour.

## Required standard for every future drawing video

All scheduled videos and manual previews must use `simple_tutorial.py`, the proven natural Bézier drawing engine used for the whale tutorial. A new subject is not eligible for the publishing schedule until it has its own carefully authored organic outlines, clearly staged visible drawing steps, a complete colouring pass, a still completed-art hold, and subject-appropriate animation. Reuse the shared renderer, pacing, 1080x1920/30fps output and technical quality gate; author the subject geometry and motion specifically for that subject.

Do not route scheduled or published videos through `world_catalog.py` or `scene_renderer.py`: those are experimental/simple-shape renderers and do not meet the approved visual standard. The daily schedule remains three runs per day. Scheduled selection uses the next unused entry from `simple_tutorial.py` and its history. A successful FFmpeg/quality-gate run confirms technical validity, not aesthetic quality; inspect new subjects visually before adding them to the scheduled catalogue.

## Procedural 3D Grand Prix (experimental preview)

A separate no-AI Blender renderer lives in race_blender.py. It builds an original stylized 3D circuit, three detailed sports cars, track furniture, lighting, a start/finish gantry, and animated racing lines with speed differences for overtaking. It does not change the approved drawing tutorial engine or the daily Buffer schedule.

- Local quick preview: blender -b -t 2 --python race_blender.py -- --preview
- Cloud quick preview: push a change to feature/cartoon-car-race; the dedicated GitHub Actions workflow renders a 720x1280, 24fps, 4-second MP4 and uploads the MP4 plus grand_prix.blend.
- Full master (manual workflow only): choose full_render=true; this renders 1080x1920, 60fps, 60 seconds.
- No Buffer/TikTok publishing is performed by this workflow. The race remains manual-preview-only until the video has been visually reviewed and approved.

The preview is a setup and render-pipeline smoke test, not the final 60–90 second premium race. A successful FFmpeg/ffprobe check verifies technical properties only; inspect the actual video before approval.
