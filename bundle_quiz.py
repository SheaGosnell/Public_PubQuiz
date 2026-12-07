import json
import os
from pathlib import Path
import re
import zipfile


def bundle_quiz_zip(
    html_file="pub_quiz.html",
    output_zip="pub_quiz_bundle.zip",
    pdf_file="team_sheets.pdf",
    answer_key="answer_key.pdf"
):
  """Packages the exported manim-slides HTML, its generated assets folder,

  only the overlay media files referenced in mediaMap, and optional PDF sheets
  into a standalone ZIP file ready for venue transfer.
  """
  html_path = Path(html_file).resolve()
  base_dir = html_path.parent

  if not html_path.exists():
    raise FileNotFoundError(f"HTML file not found: {html_path}")

  html_content = html_path.read_text(encoding="utf-8")

  # manim-slides creates "<html_stem>_assets" next to the HTML file
  manim_assets_dir = base_dir / f"{html_path.stem}_assets"

  # Extract exact media paths from `const mediaMap = {...};` in the HTML
  overlay_files = set()
  match = re.search(r"const\s+mediaMap\s*=\s*(\{.*?\});", html_content)
  if match:
    try:
      media_map = json.loads(match.group(1))
      for entry in media_map.values():
        rel_media = entry.get("media")
        if rel_media:
          overlay_files.add(rel_media)
    except json.JSONDecodeError as e:
      print(f"Warning: Could not parse mediaMap JSON ({e}).")

  with zipfile.ZipFile(
      output_zip, "w", compression=zipfile.ZIP_DEFLATED
  ) as zf:
    # 1. Add the main HTML presentation
    zf.write(html_path, arcname=html_path.name)

    # 2. Add the entire <stem>_assets/ folder (Manim videos + --offline Reveal.js files)
    if manim_assets_dir.exists() and manim_assets_dir.is_dir():
      for root, _, files in os.walk(manim_assets_dir):
        for file in files:
          full_path = Path(root) / file
          rel_path = full_path.relative_to(base_dir)
          zf.write(full_path, arcname=str(rel_path))
    else:
      print(f"Warning: {manim_assets_dir.name}/ not found.")

    # 3. Add only the specific overlay media files referenced in mediaMap
    for rel_media in sorted(overlay_files):
      media_path = (base_dir / rel_media).resolve()
      if media_path.exists():
        zf.write(media_path, arcname=rel_media)
      else:
        print(f"Warning: Overlay media missing: {rel_media}")

    # 4. Optionally include the printable answer sheets PDF if present
    if pdf_file:
      pdf_path = (base_dir / pdf_file).resolve()
      if pdf_path.exists():
        zf.write(pdf_path, arcname=pdf_path.name)
    if answer_key:
        answer_path = (base_dir / answer_key).resolve()
        if answer_path.exists():
            zf.write(answer_path, arcname=answer_path.name)

  print(f"Created {output_zip} successfully.")


if __name__ == "__main__":
    bundle_quiz_zip()