# Manim Slides Pub Quiz

The Quiz implementation is mostly AI slop, and has not been hardened or security reviewed.
This is intended to be used locally, and hosting the python code as a web service is not encouraged.

This repository is set up with an example quiz, as used for the December 2026 NZ ISIG Hamilton meetup.

## Overview
The code in this repository will take a quiz, as described in `questions.json` and generate a Manim Slides `reveal.js` slideshow.

The question slides support image files, MP3 audio, and MP4 video.

The quiz supports a variable number of: rounds, questions per round, and jokers.

## Usage
### Setup
To set up the virtual environment and install dependencies, run
```
source activate_env.sh
```
### Cleanup
To deactivate the virtual environment, and destroy all intermediate and output artefacts, run
```
source cleanup.sh
```
### Running
To run a full quiz build, run
```
python3 pub_quiz.py
```
This will generate:
- The quiz HTML and supporting media files
- Blank team answer sheets
- An answer key
- A bundled file that contains all output artefacts

### Using the Output
The bundled zip folder contains everything you need to run the quiz, as generated above.

To run the quiz on-site, open the `pub_quiz.html` file in a web browser, and use the right arrow key to progress through the slides. Support for Presentation Remotes has not been implemented.

Slides that have audio or video media files should start playing their media after a seven second delay. If this doesn't work on your browser, the media players have manual controls as a backup.


There is an intermission slide between each set of questions and the corresponding answers, to prevent accidentally displaying the first answer before collecting answer sheets.

## Customisation
Within the `pub_quiz.py` file, there is a `THEME` block. Modifying this block will change high-level design elements of the quiz, such as background image, logos, text colors, etc.

```
THEME = {
    "bg_color": "#f3f9fc",
    "bg_image": "assets/background.jpg",
    "bg_opacity": 1.0,
    "logo_left": "assets/pub_logo.png",
    "logo_right": "assets/sponsor_logo.png",
    "logo_height": 0.75,
    "logo_margin": 0.35,
    "accent_color": "#8c2d19",
    "answer_color": "#00a82d",
    "text_color": "#1f2421",
    "muted_color": "#5c6760",
}
```

Some of the theme settings are passed through to the team and answer sheet generator when run from `pub_quiz.py`, if you run `team_sheets.py` manually, update the default theme block within it to match your full quiz theme.