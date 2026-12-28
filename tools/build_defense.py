"""Assemble the same rules, matching code and Word renderer used by the local Skill."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'tools' / 'defense'
CODE = ROOT / 'scripts' / 'review'
REPO = 'https://github.com/2011185725jk-ctrl/write-competition-application'
HOME = 'https://2011185725jk-ctrl.github.io/write-competition-application/'
URL = HOME + 'defense/'


def load(path):
    return path.read_text(encoding='utf-8-sig').strip()


def literal(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace(
        '<', r'\u003c').replace('>', r'\u003e').replace('&', r'\u0026')


def hash64(s):
    return b64encode(sha256(s.encode()).digest()).decode('ascii')


def render(mark):
    projects = json.loads(load(ROOT / 'references' / 'project-review.json'))['projects']
    code = '\n'.join(load(p) for p in (CODE / 'match.js', CODE / 'layout.js', CODE / 'word.js',
                                        CODE / 'defense.js', SRC / 'reader.js', SRC / 'ui.js'))
    style = load(SRC / 'style.css')
    blocks = dict(JS_HASH=hash64(code), CSS_HASH=hash64(style), URL=URL, HOME=HOME,
                  REPO=REPO, MARK=mark, STYLE=style, SCRIPT=code, ENTRIES=literal(projects),
                  FORMATS=literal(json.loads(load(CODE / 'styles.json'))))
    page = re.sub('@([A-Z_]+)@', lambda m: blocks[m[1]], load(SRC / 'index.html'))
    assert '</script' not in code.lower() and '</style' not in style.lower()
    return (page + '\n').encode()


def build(mark, directory=ROOT / 'docs' / 'defense'):
    directory.mkdir(exist_ok=True, parents=True)
    (directory / 'index.html').write_bytes(render(mark))
    print('Built defense/index.html')


def practice(directory=ROOT / 'docs' / 'defense'):
    """Explicit allow-list. Do not copy the checkout, folders or a visitor's export."""
    page = (directory / 'index.html').read_bytes()
    text = ('答辩三问　离线练习包\n\n解压后，用现代浏览器打开 start.html。页面在本机运行，不需要安装。'
            '如果打不开 Word，请粘贴一段文字。\n\n先选一个虚构示例，用自己的话回答三问。'
            '点“记一句”即可把回答放进 Word 排练单。换成自己的材料时，请先确认比赛规则，分享前检查隐私。'
            '\n\ncards 是给队友的五张虚构练习题。扫码、获奖案例、反馈和安装入口需联网。'
            '不会自动发出任何上传请求。问题由本地规则选择，不代表评委意见。\n\n'
            '在线版　' + URL + '\n源码　' + REPO + '\n')
    files = {'start.html': page, 'README.txt': text.encode('utf-8-sig'),
             'LICENSE.txt': (ROOT / 'LICENSE').read_bytes()}
    for key in ('vision', 'survey', 'model', 'venture', 'design'):
        filename = 'cards/' + key + '.png'
        files[filename] = (directory / filename).read_bytes()
    with ZipFile(directory / 'practice.zip', 'w') as archive:
        for path, data in files.items():
            item = ZipInfo(path, (2026, 12, 28, 0, 0, 0))
            item.compress_type = ZIP_DEFLATED
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data)


if __name__ == '__main__':
    from brand import MARK
    import sys
    build(MARK)
    if '--pack' in sys.argv:
        practice()
