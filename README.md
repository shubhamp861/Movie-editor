# Movie editor for Hindi narration

Use a private GitHub repository to move code and edit decisions between your computer and Google Colab. No Google Drive or paid AI API is required. Colab still receives movie samples and any uploaded voice recording. Use material you have permission to process.

## 1. Publish this folder once

Create an empty **private** GitHub repository named `movie-editor`. Leave README, license and gitignore unchecked. From inside this folder, replace YOUR_USERNAME below. The folder is already initialized on main. If you copied the files without .git, run `git init -b main` first.

```bash
git add .gitignore README.md Movie_Editor.ipynb requirements.txt *.py Projects/Triangle/beats.json Projects/Triangle/script.txt Projects/Triangle/Triangle_Clip_Sheet.xlsx
git status --short
git commit -m "Add movie editor and Triangle project"
git remote add origin https://github.com/YOUR_USERNAME/movie-editor.git
git push -u origin main
```

Use your normal GitHub authentication on your computer. Never put a token in the remote URL, notebook, code or Git. The Hindi script and reference spreadsheet are included. The original movie, recording, temporary images and previews stay outside version control. The spreadsheet is for human review only.

## 2. Prepare the upload locally

Triangle already has a prepared **.local/Triangle/frames.zip** on the original computer. Hidden folders may require Ctrl+H in your file picker. Skip preprocessing if you have this file. It is intentionally absent from clones.

For another copy or sampling interval, install Python 3.10+ and FFmpeg with ffprobe on PATH. Run from the repository root. The original movie stays in the sibling Projects folder.

```bash
python3 prepare.py ../Projects/Triangle/*.mp4 Triangle 5
```

This decodes the movie locally and packages 384-pixel-wide JPEGs every five seconds with movie metadata. Lower the last number to 2 for more detail and a larger upload. Keep the same movie for export. No movie audio is uploaded.

Optional local smoke test without a GPU or Python dependencies:

```bash
python3 test_local.py
python3 demo.py ../Projects/Triangle/*.mp4
```

The demo uses hand-picked timestamps for this specific Triangle copy. It writes a silent opening to .local/demo/opening.mp4 and refuses to overwrite it.

## 3. Run Colab

1. Open [Google Colab](https://colab.research.google.com/) and upload **Movie_Editor.ipynb** from this folder. This avoids needing GitHub access just to open the notebook.
2. Choose a GPU under Runtime → Change runtime type if available. CPU will be slower.
3. Create a short-lived [fine-grained GitHub token](https://github.com/settings/personal-access-tokens/new) limited to this repository. Give Contents read and write for push, or read only for a manual timeline download. In Colab's key panel, add **GH_TOKEN** and allow this notebook access. Only run reviewed, trusted code.
4. In the first code cell set repo to YOUR_USERNAME/movie-editor. Run it to clone and install. Use a fresh runtime for a new Git revision. The notebook reuses an existing checkout during retries.
5. Uncheck with_voice for a silent draft. Run the upload cell and select frames.zip. When your recording is ready, check with_voice and select frames.zip and one Hindi WAV, MP3, M4A, M4B or FLAC together.
6. Run analysis. The first run downloads model weights. The timeline downloads automatically. Check the narration and source seconds. The last cell optionally commits and pushes the timeline and image features to main. Run it only if you want those files in the private repository.
7. After a push, run `git pull --ff-only` locally. If you skipped push, save the downloaded timeline.json in Projects/Triangle/. Keep a copy of manual edits before regenerating.

If push is rejected because main changed, keep the downloaded timeline, pull locally and add it manually. Do not force push. Revoke the token when finished.

## 4. Review and render locally

For a silent draft, run:

```bash
python3 editor.py render ../Projects/Triangle/*.mp4 --limit 60 --output review.mp4
```

Open Projects/Triangle/timeline.json. Each shot has narration text, start and end in narration seconds, source in movie seconds and up to four alternatives. Replace source with an alternative or any precise movie timestamp. Set clip to 2 for two seconds of movement followed by a still. Zero means a screenshot. Clips are muted and capped at three seconds. Keep narration intervals continuous. Use a new output filename for each render.

For the full voiced edit, first rerun analysis with the recording, then use that same audio locally:

```bash
python3 editor.py render ../Projects/Triangle/*.mp4 --voice ../Projects/Triangle/voice_over.m4b --output Triangle-final.mp4
```

Omit --voice for a full silent draft. Export is H.264, 1280×720, 24 fps, letterboxed to preserve framing, with AAC narration when supplied.

## Scope and limitations

- Without voice, timing uses 145 words per minute and the script's pause tags. With voice, faster-whisper small matches Hindi word sequences and interpolates gaps. Check alignment around changed lines or long pauses.
- Multilingual CLIP compares script chunks to sampled images. It does not identify individual characters, understand every plot detail or distinguish repeated loops reliably. Samples can miss brief action. Review picks before publishing. Clips are chosen manually.
- Features are cached in Projects/Triangle/features.npz every batch. Resume in the same runtime by rerunning analysis. A runtime reset loses unpushed work. Once pushed, matching features can be reused after cloning and uploading the same archive. Changing sampling or movie invalidates the cache.
- For another project create Projects/Name/script.txt in UTF-8, commit it, use Name in prepare.py and the notebook, and add --project Name when rendering. Use a simple name with letters, numbers, underscores or hyphens.
- Local tests exercise timing and FFmpeg. Colab package installation, GPU matching, recorded Hindi alignment and GitHub authentication require a live run.

### Triangle shot selection
Triangle uses Projects/Triangle/beats.json by default. Each phrase starts a selected movie frame (source in seconds). The editor holds it until the next phrase, including through pauses. Delete a beat to extend the preceding shot, or add a phrase and timestamp in narration order. The first phrase must begin the script. Colab skips visual ranking for this plan and uses the recording to align the script. The remaining scenes are draft choices for review. CLIP alternatives and feature caching apply only to projects without beats.json.

Local 30-second preview with estimated timing for the supplied recording:
`python3 demo.py ../Projects/Triangle/*.mp4 ../Projects/Triangle/voice_over.m4b`
