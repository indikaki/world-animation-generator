# World Animation Generator

## Detailed reference drawing

Scheduled jobs now select unused public-domain stand-alone illustrations from The Metropolitan Museum of Art's free Open Access collection. The reference engine removes background paper when possible, traces continuous luminance and colour boundaries, completes the outline before colouring, then reveals the original reference colours. No paid AI API. Source ID and title are reserved in the existing history before Buffer enqueue. If no suitable reference passes the checks, the job fails instead of returning to basic geometric art.

Run `python reference_art.py --met-id 36043` for the reviewed bird preview, or `python reference_art.py --reference my_picture.png --title "My picture"` for an original or authorized local picture. Add `--preview` to generate stills instead of a video. Outputs are 1080x1920, 30 fps, 16 seconds, with outline/reference/source metadata artifacts. A manual Actions run with topic `reference` renders the bird without publishing. Existing Rabbit V11 and Flower V11 remain available through manual topics.

The final colour phase retains the selected reference's original artwork; it is not a new illustration or articulated character animation. Automatic line extraction and background isolation can be imperfect, and technical gates cannot certify aesthetic quality. Source: https://metmuseum.github.io/ (Open Access / CC0).
