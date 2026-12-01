"""Build docs/index.html (calculator and results, one self-contained page) from results/ and web/.

python dashboard/build.py            # write docs/index.html
python dashboard/build.py --stdout   # print it
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import data  # noqa: E402


def payload():
    return dict(version=data.version(), examples=data.examples(), atmosphere=data.atmosphere(), passes=data.passes(),
                checks=data.checks(), limits=data.limits())


def render():
    web = data.ROOT / "web"
    html = (HERE / "template.html").read_text()
    safe = lambda t: t.replace("</", "<\\/")  # noqa: E731
    for k, v in (("__CSS__", (HERE / "style.css").read_text()), ("__LB__", safe((web / "linkbudget.js").read_text())),
                 ("__ATM__", safe((web / "atmosphere.js").read_text())), ("__APP__", safe((HERE / "app.js").read_text())),
                 ("__DATA__", safe(json.dumps(payload(), separators=(",", ":"), allow_nan=False))),
                 ("__REPO__", data.REPO), ("__PAGES__", data.PAGES), ("__VERSION__", data.version())):
        html = html.replace(k, v)
    return html


if __name__ == "__main__":
    if "--stdout" in sys.argv:
        sys.stdout.write(render())
    else:
        (data.ROOT / "docs" / "index.html").write_text(render())
        print("wrote docs/index.html")
