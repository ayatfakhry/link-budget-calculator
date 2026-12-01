"""Data layer for both dashboards: every number comes from results/ and carries its source."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from linkbudget import __version__  # noqa: E402

REPO = "https://github.com/ayatfakhry/link-budget-calculator"
PAGES = "https://ayatfakhry.github.io/link-budget-calculator/"


def load(name):
    return json.loads((ROOT / name).read_text())


def src(value, file, path="*"):
    return {"value": value, "source": file, "path": path}


def version():
    return __version__


def examples():
    return src(load("results/examples.json"), "results/examples.json")


def atmosphere():
    a = load("results/atmosphere.json")
    return src(dict(model=a["model"], elevation=a["elevation_deg"], p_keys=[str(x) for x in a["p_percent"]], sites=list(a["sites"]), bands=a["bands"],
                    tables={k: dict(total=v["total_db"], noise=v["extra_noise_k"], gases=v["gases_db"], clouds=v["clouds_db"],
                                    rain=v["rain_db"], scint=v["scintillation_db"], scint_included=v["scintillation_included"])
                            for k, v in a["tables"].items()}), "results/atmosphere.json")


def passes():
    p = load("results/passes.json")
    links = {}
    for name, v in p["links"].items():
        links[name] = dict(rate=v["data_rate_bps"], **{case: dict(passes=v[case]["passes"], up_s=v[case]["total_link_up_s"],
                                                                volume_gbit=v[case]["total_volume_gbit"]) for case in ("free_space", "itu_p0.1")})
    return src(dict(site=p["site"], start=p["start_utc"], hours=p["hours"], p_atm=p["p_percent_atmosphere"], links=links,
                    rr=p["validation_range_rate"], rr_posthoc=p["validation_range_rate_posthoc"]), "results/passes.json")


def checks():
    fm, rg = load("results/validation_formulas.json"), load("results/validation_range.json")
    return dict(formulas=src(fm, "results/validation_formulas.json"), range=src(rg, "results/validation_range.json"))


def limits():
    text = (ROOT / "README.md").read_text()
    block = text.split("## Limits", 1)[1].split("\n## ", 1)[0].split("\nLicence")[0]
    return [re.sub(r"\s+", " ", ln[2:]).strip() for ln in block.splitlines() if ln.startswith("- ")]
