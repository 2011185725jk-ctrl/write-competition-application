<h1 align="center">Competition Assistant</h1>

<p align="center">Find past winners, verify the source and take an editable Word checklist to your team.</p>

<p align="center">
  <strong><a href="https://2011185725jk-ctrl.github.io/write-competition-application/en/">Try a brief</a></strong> &ensp; / &ensp; <a href="https://2011185725jk-ctrl.github.io/write-competition-application/en/#try-speed">View a match</a> &ensp; / &ensp; <a href="#installation">Install</a> &ensp; / &ensp; <a href="README.md">中文</a>
</p>

[Try a three-question defense rehearsal in Chinese](https://2011185725jk-ctrl.github.io/write-competition-application/defense/). Practice on a fictional case or use a short excerpt from a local Word file. The page uses offline rules and exports an editable checklist.

**Competition Assistant** matches a project idea to past winners and points you to a specific chart, passage or comparison. Download an editable Word worksheet to check the evidence for your own project.

> Our robot can climb a flat wall but loses contact at corners. What should we measure after changing the joint?

[Try this example](https://2011185725jk-ctrl.github.io/write-competition-application/en/#try-robot) to see a gold-winning university project, the limit of its public profile and three checks for the prototype. [Compare two heat-wave models](https://2011185725jk-ctrl.github.io/write-competition-application/en/#try-heat) to see how different teams addressed the same problem.

The [English search page](https://2011185725jk-ctrl.github.io/write-competition-application/en/) covers **85 projects and 96 records**. Your brief stays in the browser. No account or installation is required. Choose **Search by keyword** to filter by competition and save a reading list with original sources.

Install the full skill in Codex or Antigravity to retrieve original files, check the official template and format an illustrated Word draft.

### From a project brief to an illustrated manuscript

[Open the three-page engineering example](https://2011185725jk-ctrl.github.io/write-competition-application/figures/) or [download its editable Word file](https://2011185725jk-ctrl.github.io/write-competition-application/figures/illustrated-example.docx). In the [English exercise](examples/pipe-trial.md), a pipe wall description becomes a cutaway with three labeled thicknesses. The next section shows a three-point bending fixture. The drawings are local, original schematics. They cannot establish that an experiment took place.

```bash
python scripts/prepare_submission.py examples/pipe-trial.md --out ../pipe-demo
python scripts/illustrate_docx.py your-manuscript.docx --out ../figures
```

Open `index.html` for the graphics, their JSON recipes and the page proof. Existing Word documents produce a separate figure pack by default. Use `--free-layout` only for your own editable manuscript when the event permits insertion. Approved photos and manual figures take priority. Fixed templates, evidence and private material need separate review. [Figure options and restrictions](references/original-graphics.md)

[Look up 9,183 award records in China](https://2011185725jk-ctrl.github.io/write-competition-application/awards/) by institution or topic. The [same title, two awards](https://2011185725jk-ctrl.github.io/write-competition-application/awards/#compare) example shows why the event and edition matter. Open the source list at its PDF page or save up to eight records as a Word worksheet. The award index and its controls are in Chinese.

[Browse five editable Word examples](https://2011185725jk-ctrl.github.io/write-competition-application/samples/) including a three-page application, an illustrated engineering trial and a break-even analysis. The free-layout engine chooses a style from the material. You can override it or use a monochrome version for print. Locked competition forms keep their layout.

## Featured projects

| Project | Primary material | What to compare |
| --- | --- | --- |
| [BUPT · Challenge Cup](https://2011185725jk-ctrl.github.io/write-competition-application/en/#case-cc19-bupt-deck) | 27-slide presentation and technical excerpt | Slide 5 and page 11 of the original compilation show how the same architecture works in two formats. |
| [University of Waterloo · CFA Research Challenge](https://2011185725jk-ctrl.github.io/write-competition-application/en/#case-cfa-rc-2026) | Equity research report and presentation | Trace the growth assumptions from the written analysis to the valuation. |
| [Urban heat · M3 Challenge](https://2011185725jk-ctrl.github.io/write-competition-application/en/#heat) | Three modelling papers | Compare the assumptions and validation methods for the same problem. |

## Installation

[Verify and install the v11.6.2 archive](references/commands.en.md) or use the [Skills CLI](https://github.com/vercel-labs/skills) command below with Node.js 22.20 or newer. A [text-only edition](https://github.com/2011185725jk-ctrl/write-competition-application/tree/offline) is available for users who prefer a Markdown worksheet.

```bash
npx skills@1.12.2 add https://github.com/2011185725jk-ctrl/write-competition-application/tree/v11.6.2 --skill write-competition-application
```

In the installed skill directory, try an offline example with Node.js 18 or later. Pick a fresh output directory each time.

```bash
node scripts/review.cjs --demo speed --lang en --out ../my-review
```

[Use a brief of your own](references/project-review.md) or [download the English page](https://github.com/2011185725jk-ctrl/write-competition-application/releases/latest/download/competition-search-en.html) for offline matching. For source downloads and illustrated drafts, use an [isolated environment](references/commands.en.md) with standard CPython 3.12–3.14. Run these commands after activation.

```bash
python -m pip install --require-hashes --only-binary=:all: -r requirements.lock
python scripts/quickstart.py
```

Open the generated `index.html` to inspect the example diagram, source data and editable Word document. This offline exercise uses synthetic data and needs no Office installation or case library.

**Missing files?** Some directories distribute incomplete copies. If `requirements.txt` or `scripts/quickstart.py` is missing, get the complete `.skill` archive from [GitHub Releases](https://github.com/2011185725jk-ctrl/write-competition-application/releases/latest). Keep any local changes and project files separate.

## Citation

Use GitHub’s **Cite this repository** action or download [BibTeX](citation.bib) or [CITATION.cff](CITATION.cff) to credit the software. To cite an award entry, credit the original authors and publisher. Public project links carry only a record ID. [Download the Chinese poster](https://2011185725jk-ctrl.github.io/write-competition-application/poster.png) or [report how the tool worked for you](https://github.com/2011185725jk-ctrl/write-competition-application/issues/new?template=feedback.yml).

## Sources and coverage

Our urban heat example matched a [Challenge Cup project](https://www.hznu.edu.cn/c/2023-10-31/2891267.shtml) in China and retrieved [three complete M3 Challenge solutions](https://m3challenge.siam.org/resources/archives/2025-year-at-a-glance/2025-winning-solutions/). We could study the topic from the university's account and compare writing, charts and page layout in the full solutions.

For a Chinese national first-prize entry, open [the BUPT team’s Challenge Cup presentation](https://2011185725jk-ctrl.github.io/write-competition-application/en/#case-cc19-bupt-deck). Compare slide 5 with page 11 of the original technical document, then see how slides 16–19 handle speed and accuracy. Only pages 7–42 of the compiled PDF go into the local library.

The **96 records** include 21 complete works, 11 presentations (one Challenge Cup PPTX and ten CFA global champion slide decks), one team script, one technical excerpt and 62 showcases or reports. The local library also indexes **9,183 award-list entries** from two Chinese competitions. One project can have several records. We are still looking for verified complete application forms and business plans from those two competitions. [Recommend a public source](https://github.com/2011185725jk-ctrl/write-competition-application/issues/new?template=share-case.yml).

## Try it on your own work

| Have this ready | Ask the agent |
| --- | --- |
| A competition announcement | Find this year's forms and scoring criteria. Check eligibility and deadlines on the organizer's site. |
| A rough draft | Flag the three claims most in need of evidence. Point to the relevant paragraph and propose a revision. |
| Photos and data | Pick images that explain the mechanism. Keep our measurements separate from outside illustrations. |
| A final submission | Check the required fields, word limits, anonymity and file format. Show me the pages that need attention. |

New public works can be checked and saved in a private library for later projects. The tool analyses local files. It does not train a model. Respect the rules on collaboration and AI assistance. Verify reuse rights and keep private entries out of public issues.

[Commands and advanced examples](references/commands.en.md) · [Global playbook](references/global-playbook.md) · [Original downloads](references/auto-production.md) · [Changelog](CHANGELOG.md) · [MIT](LICENSE)
