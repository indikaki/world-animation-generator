# World Animation Generator

## Automatic easy drawing + animation

Scheduled videos now use original, recognizable anatomy-inspired cartoon shapes with organic Bézier curves, tapered fins/limbs, gradient shading and highlights. Each tutorial reveals only the visible completed outline and details (hidden attachment edges are omitted) in three clear stages, pauses 3.5 seconds after each, colours the illustration over 14 seconds, holds the complete drawing for 4 seconds, then shows 12 seconds of articulated or flowing motion. The initial six subjects are a whale, snail, turtle, jellyfish, ladybug and octopus. After the first rotation, the engine uses distinct numbered designs with varied proportions and colours. History reserves unique designs before Buffer enqueue. No paid APIs or outside art.

A push to main changing `simple_tutorial.py` triggers a whale preview without publishing. Manual runs can select a subject and explicitly enable the queue option to enqueue a validated, unused design in Buffer. The exact release commit message `Queue upgraded cartoon once` triggers one auto-selected unused design for publishing. Ordinary pushes remain preview-only. The daily three-run schedule and Buffer channel setup remain unchanged; reruns are preview-only to avoid duplicate posts.

The previous detailed reference engine, Rabbit V11, Flower V11 and other manual previews remain available. The animated simple tutorials use the existing 1080x1920, 30 FPS quality gate, with separate checks for visible drawing steps, colouring, study pauses and final motion. Technical checks cannot guarantee artistic quality.

Run `python simple_tutorial.py --topic whale` or omit the topic for the next unused design. Use `--preview` for stills.

## Universal drawing catalog

The shared procedural catalog currently contains 34 reusable subjects across animals, nature, vehicles, household objects, food, weather and space. Run `python world_catalog.py --list` to inspect it, `python world_catalog.py --index 0` to render a specific subject, or `python world_catalog.py --index auto` to select the next unused subject from `world_history.json`. The output is a vertical H.264 MP4 plus a caption and `selected_topic.txt`.

GitHub Actions supports a manual `catalog` preview (publishing remains off unless the queue option is explicitly enabled). Scheduled runs now use the catalog's next unused subject and retain the existing three daily schedule and Buffer queue. This is an extensible procedural library, not yet an unrestricted text-to-any-image generator: a genuinely new subject still needs reusable vector geometry added to the catalog. The automated technical gate checks the video; visual quality still needs sample-by-sample review.
