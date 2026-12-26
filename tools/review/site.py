"""Assemble matching and Word export into the existing single-file CSP-protected pages."""

import json
from .content import HERE, questions


def encode(data):
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")


def integrate(html, data, lang):
    def tr(zh, en):
        return en if lang == "en" else zh

    box = f"""
    <div class="modes" role="group" aria-label="{tr('查找方式','Search mode')}">
      <button id="modeBrief" aria-pressed="true" aria-controls="briefPane">{tr('按选题匹配','Match a brief')}</button>
      <button id="modeBrowse" aria-pressed="false" aria-controls="browsePane">{tr('按关键词检索','Search by keyword')}</button>
      <a class="awardJump" href="https://2011185725jk-ctrl.github.io/write-competition-application/awards/" hreflang="zh-CN">{tr('查获奖名单','Awards in China')} ↗</a>
    </div>
    <div id="briefPane">
      <div class="composer">
        <textarea id="brief" rows="2" maxlength="640" spellcheck="false" autocomplete="off" aria-label="{tr('描述选题和你想解决的问题','Describe your project and what you need to test')}" placeholder="{tr('例：爬壁机器人在外墙巡检时，一转过墙角就会掉下来。怎样验证改进效果？','Our robot loses contact when it turns a corner on a wall. How should we test the new joint?')}"></textarea>
        <div class="goRow">
          <span class="private"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3"/></svg>{tr('在本机匹配，选题不上传','Processed on this device')}</span>
          <button class="runReview" id="runReview">{tr('找相似作品','Find matches')} <span aria-hidden="true">→</span></button>
        </div>
      </div>
      <div id="demos" class="samples"><span>{tr('试一试','Try')}</span></div>
    </div>
    <div id="browsePane" hidden>"""
    intro = tr('<h1>按选题找获奖作品</h1><p>输入你的项目难题，找到值得读的案例和需要补的证据。清单可下载为 Word。</p>',
               '<h1>Find a winning example</h1><p>Describe your project. See what to read, what to test and what to put in your Word checklist.</p>')
    summary = f"""<section class="reviewWrap wrap" id="reviewPanel" tabindex="-1" hidden aria-labelledby="planTitle">
  <div class="planTop">
    <h2 id="planTitle" role="status"></h2>
    <button id="editBrief">{tr('修改选题','Edit brief')}</button>
  </div>
  <p id="reviewQuestion" hidden></p>
  <div id="plan"></div>
  <div class="planBase">
    <button id="toLibrary">{tr('检索全部作品','Browse all projects')} →</button>
    <a href="https://2011185725jk-ctrl.github.io/write-competition-application/awards/" target="_blank" rel="noreferrer noopener">{tr('按学校查 9,183 条获奖记录','Look up 9,183 award records (Chinese)')} ↗</a>
    <a id="tellUs" href="https://github.com/2011185725jk-ctrl/write-competition-application/issues/new?template=feedback.yml" target="_blank" rel="noreferrer noopener">{tr('反馈匹配问题（GitHub 公开）','Send public feedback on GitHub')} ↗</a>
  </div>
</section>"""
    payload = '<script id="prompts" type="application/json">' + encode(questions(extra=True)) + '</script>'
    styles = (HERE.parents[1] / "scripts/review/styles.json").read_text(encoding="utf8")
    payload += '\n<script id="formats" type="application/json">' + encode(json.loads(styles)) + '</script>'
    if lang == "zh":
        payload += '\n<script id="entries" type="application/json">' + encode(data) + '</script>'
    blocks = {
        "INTRO": intro, "REVIEW_BOX": box.lstrip(), "REVIEW_PANEL": summary, "BANK": payload,
        "REVIEW_STYLE": (HERE / "review.css").read_text(encoding="utf-8").strip(),
        "REVIEW_JS": "\n".join(file.read_text(encoding="utf-8").strip() for file in (
            HERE.parents[1] / "scripts/review/match.js",
            HERE.parents[1] / "scripts/review/layout.js", HERE.parents[1] / "scripts/review/word.js", HERE / "ui.js")),
    }
    for marker, value in blocks.items():
        key = "@" + marker + "@"
        if html.count(key) != 1:
            raise ValueError(f"Missing or repeated {marker}")
        html = html.replace(key, value)
    return html
