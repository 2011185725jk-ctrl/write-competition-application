# Competition Assistant

**Find winning entries close to your own idea.** Read the original files, compare how teams presented their evidence and prepare an editable draft.

[简体中文](README.md) · [Install manually](references/commands.en.md) · [Search example](examples/case-search.png) · [Example page](examples/engineering-preview.png) · [Case library](references/case-library.md)

## Start with one question

Paste this into a file-capable agent such as Codex or Antigravity.

```text
Install this skill and its Python dependencies, then build a local case library.
https://github.com/2011185725jk-ctrl/write-competition-application

I'm modelling urban heat waves. Find comparable winners, save the available full papers
and show me where each team tested its predictions. Separate other competitions from mine.
```

Prefer a terminal? Run `npx skills add 2011185725jk-ctrl/write-competition-application` using the [Skills CLI](https://github.com/vercel-labs/skills), then run `python -m pip install -r requirements.txt` from the installed skill folder with Python 3.10 or later.

## What a real search returned

Our urban heat example matched a [Challenge Cup project](https://www.hznu.edu.cn/c/2023-10-31/2891267.shtml) in China and retrieved [three complete M3 Challenge solutions](https://m3challenge.siam.org/resources/archives/2025-year-at-a-glance/2025-winning-solutions/). We could study the topic from the university's account and compare writing, charts and page layout in the full solutions.

The current sources yielded **9,183 award-list entries** from two Chinese competitions, **57 showcases and news records** and **16 full works** across modelling, research, essays and business. Counts describe records, so one project may have multiple sources. We have yet to verify a complete competition manuscript from the Challenge Cup or China International College Students’ Innovation Competition. Availability varies by publisher.

## Try it on your own work

| Have this ready | Ask the agent |
| --- | --- |
| A competition announcement | Find this year's forms and scoring criteria. Check eligibility and deadlines on the organizer's site. |
| A rough draft | Flag the three claims most in need of evidence. Point to the relevant paragraph and propose a revision. |
| Photos and data | Pick images that explain the mechanism. Keep our measurements separate from outside illustrations. |
| A final submission | Check the required fields, word limits, anonymity and file format. Show me the pages that need attention. |

New public works can be checked and saved in a private library for later projects. The tool analyses local files. It does not train a model. Respect the rules on collaboration and AI assistance. Verify reuse rights and keep private entries out of public issues.

[Commands and advanced examples](references/commands.en.md) · [Global playbook](references/global-playbook.md) · [Original downloads](references/auto-production.md) · [Changelog](CHANGELOG.md) · [MIT](LICENSE)
