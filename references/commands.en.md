# Installation and command reference

[Home](../README.en.md) · [Case library](case-library.md)

## Install

For a brief review and an editable checklist, [run the standalone Node command](project-review.md#working-with-a-brief). The illustrated drafting workflow below uses Python. If you prefer an isolated environment, see the [Windows, macOS and Linux commands](commands.md#在独立环境里安装-python-依赖).

Clone the full directory into a skill path supported by your agent. For an agent that reads project-local skills, run the following commands. The tools use Python 3.10 or later. A virtual environment is recommended.

```bash
git clone --branch v11.6.2 --depth 1 https://github.com/2011185725jk-ctrl/write-competition-application.git .agents/skills/write-competition-application
cd .agents/skills/write-competition-application
```

## Optional Python tools

For a project with an existing virtual environment, activate it before running these commands. On Windows x64 we tested a clean standard CPython 3.14 environment. The lock includes PyPI wheel hashes for standard CPython 3.12–3.14 on common Windows, macOS and Linux systems, subject to availability.

```bash
python -m pip install --require-hashes --only-binary=:all: -r requirements.lock
python -m pip check
python scripts/quickstart.py
```

A missing wheel or a hash mismatch stops installation. If an older CPython 3.10 or 3.11 environment is essential, manually review the floating constraints in `requirements.txt` and install them in a separate environment. This alternative does not provide the version and integrity guarantees of the lock. Installing the skill alone does not require installing Python packages, starting a case library, or sharing a project.

### Project files and saved sources

Keep a job and its input files together. For an explicitly chosen folder of additional materials, use `--input-dir ../photos` with `prepare_submission.py`. That directory is read-only for job inputs. Select a separate read/write library with `--library-dir ../case-library`. Both options belong on the command line. Referenced input paths in JSON resolve relative to the job or to the project specification, never relative to the extra folder.

To review a public copy already saved from an organizer, run `python scripts/competition_sources.py --page https://example.org/list.pdf --saved-pdf ./list.pdf --out ./review.json`. Replace the example URL with the original. For a saved HTML page use `--saved-html` instead. The local mode does not contact the site or verify the source URL. Check authorship, publication date and edition separately.

## Install a release archive

Download `write-competition-application.skill` and `SHA256SUMS.txt` from the same [GitHub release](https://github.com/2011185725jk-ctrl/write-competition-application/releases/tag/v11.6.2). Run this in the download directory. If the digest differs from the entry for the archive, stop and fetch it again from the release.

```bash
python -c "from pathlib import Path; import hashlib; print(hashlib.sha256(Path('write-competition-application.skill').read_bytes()).hexdigest())"
```

Extract the ZIP archive into a new folder with `python -m zipfile -e write-competition-application.skill competition-unpack`. Place the enclosed `write-competition-application` folder in the agent's skill directory. Keep local changes and private libraries separate. If you need the Python tools, set up the separate environment above and run the offline example. If a local script is missing, restore it from the full archive. Never try to install a project module by its name from a package index.

## Choose a Word layout

Free-form drafts and worksheets select a layout from the material. Use `--style auto` or choose `scholar`, `technical`, `business`, `editorial` or `mono`. A fixed organizer template takes precedence. Monochrome styling leaves evidence photos intact. [Browse rendered Word pages](https://2011185725jk-ctrl.github.io/write-competition-application/samples/).

```bash
node scripts/review.cjs --lang en --demo robot --style mono --out ../print-copy
python scripts/build_docx.py examples/application-demo.json ../application.docx
```

The first command produces an English worksheet. The second creates a sample research application in Chinese with simulated data.

## Download originals and prepare an illustrated draft

Ask the agent to locate the organizer, download permitted past entries and official templates, retrieve high-resolution images and match them to your text. The agent creates the job file and checks the originals. Try this independent practice example.

```bash
python scripts/prepare_submission.py examples/heat-island.json --out ../heat-practice
```

Open `index.html` in the output folder. The job retrieves a public past paper and looks for two diagrams. Results vary with site availability and licensing. Images are screened by topic, rights metadata and actual dimensions (default long edge 1600 px, short edge 900 px). The agent inspects the pictures before final use. Word is editable. PDF and page previews require LibreOffice or Windows Word.

Use `--materials-only` for files alone, `--reuse path/to/manifest.json` to reflow verified local bytes, or `--offline` for explicitly supplied local files. Use a fresh output folder. [Configuration and review](auto-production.md) covers approved hosts, figure slots, topic aliases, original SHA-256 checks and filling a verified DOCX copy. Organizer documents are kept separately from illustrative images. Never treat third-party work as evidence of your own results.

## Build an offline directory

```bash
python scripts/competition_sources.py --out dist/events.json
python scripts/collect_materials.py --include dist/events.json --out dist/library.json --html dist/library.html
```

Open `dist/library.html` and switch to English. Search, filter and export your picks before closing the page. The [starter directory](competition-sources.json) contains 40 contests or platforms and 71 additional resource records across 14 categories. These are discovery leads. Dates, eligibility and availability must be checked for the current edition. For an unlisted contest use its native name, local governing body and official website. The tool generates search hints in 14 languages. It does not translate names or run a general web search.

## Collect public materials

```bash
python scripts/competition_sources.py --event "WSDC" --languages en es --out dist/debate.json
python scripts/collect_materials.py --providers crossref datacite github archive openverse commons nasa --public-query "urban heat island" --limit 5 --out dist/heat.json --html dist/heat.html
```

Use relevant providers only. Public queries are sent to the selected services. Local JSON imports stay local. Metadata is not an endorsement or reuse license. Check asset credits, data permissions, prior work and AI policies. The collector records errors and preserves successful results when another source is unavailable. See the [guide](collecting-materials.md) for HTML link extraction, explicit PDF archiving, multilingual queries and deduplication.

## Check an entry

`scripts/check_entry.py` works offline. Save a JSON manifest next to your files, recording only requirements that actually apply. This illustrative example checks the exact column order and the identifier set, preserving leading zeros.

```json
{"files":[{"path":"submission.csv","kind":"csv","columns":["id","score"],"id_column":"id","reference":"sample.csv"}]}
```

```bash
python scripts/check_entry.py ../project/entry.json
```

The checker also handles ZIP file lists, image pixel dimensions, UTF-8 text counts and byte limits. Record a deadline only when its UTC offset is known. A pass covers the specified structural checks. Review the content and official rules separately. No uploads, payments or registrations are performed.

The original Chinese application workflow, local image indexing, optional Windows or Tesseract OCR, template filling, illustrated Word output and PDF review remain available. Some specialist documentation and diagnostic messages are in Chinese.

## Contribute

Submit primary organizer links, native names and common aliases. Avoid private entrant materials, copyrighted submissions and changing deadlines. Run `python -m unittest discover -s tests -v` offline before proposing a change. To build a local archive, run `python scripts/pack_skill.py . --out dist/write-competition-application.skill`.

[MIT license](../LICENSE)
