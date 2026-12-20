"""Publish only the tag's prequalified H2KG bytes. No regeneration or asset replacement."""
from pathlib import Path
import hashlib, json, os, subprocess, zipfile
from urllib.request import urlopen, Request
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
REPO = "ViMiLabs/AIMWORKS"
TAG = "v2.4.0"
BASE = "https://vimilabs.github.io/AIMWORKS/ontology/releases/2.4.0/"
PREFIX = "ontology/releases/2.4.0/"
NAME = "h2kg-release-bundle-2.4.0.zip"
SHA = "f8c4d00ba6f952c22a3dbfd541701714d737b9dfaac8a540fb6aa79fa8ff9618"
SITE = "44f90f0c3203eea122d296558022245b028061f7d3ac5adc903494c60c260e51"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(url, limit):
    with urlopen(Request(url, headers={"Cache-Control": "no-cache", "Accept-Encoding": "identity"}), timeout=90) as r:
        check(r.status == 200 and r.url.startswith("https://"), "HTTP response")
        return r.read(limit + 1)


def files():
    pins = json.loads((ROOT / "pins.json").read_bytes())["publish"]
    path = ROOT / pins["file"]
    check(path.parent == ROOT and sha(path.read_bytes()) == SITE == pins["sha256"], "Pages archive")
    with zipfile.ZipFile(path) as site:
        assets = {k: site.read(PREFIX+k) for k in (NAME, NAME+".sha256")}
        check(sha(assets[NAME]) == SHA, NAME)
        check(assets[NAME+".sha256"] == (SHA+"  "+NAME+"\n").encode(), "sidecar")
        import io
        with zipfile.ZipFile(io.BytesIO(assets[NAME])) as bundle:
            manifest = json.loads(bundle.read("manifest.json"))["files"]
            check(len(manifest) == 48 and len(bundle.namelist()) == 49, "manifest")
            for key, expected in manifest.items():
                check(sha(bundle.read(key)) == expected, key)
            for k in bundle.namelist():
                source = ROOT.parent / "ontology_release" / "output" / "ontology" / k
                check(bundle.read(k) == source.read_bytes() == site.read(PREFIX+k), k)
            notes = bundle.read("RELEASE_NOTES.md")
    return assets, notes


def gh(*args):
    return subprocess.check_output(["gh", *args], cwd=ROOT)


def validate(record, expected, draft, download):
    check(record["tag_name"] == TAG and record["draft"] is draft and not record["prerelease"], "release state")
    assets = record["assets"]
    check(len(assets) == len(expected) and {a["name"] for a in assets} == set(expected), "asset names")
    for a in assets:
        k = a["name"]
        data = expected[k]
        check(a["state"] == "uploaded" and len(data) == a["size"], k)
        if a.get("digest"):
            check(a["digest"] == "sha256:"+sha(data), "server digest")
        check(download(a) == data, "download: "+k)
        print("Draft" if draft else "Published", k, sha(data), flush=True)


def main():
    check(os.environ.get("GITHUB_REPOSITORY") == REPO and os.environ.get("GITHUB_REF") == "refs/tags/"+TAG, "tag only")
    assets, notes = files()
    for k, data in assets.items():
        check(read(BASE+k, len(data)) == data, "Pages diverged: "+k)
    api = "repos/"+REPO+"/releases"
    def existing():
        all_pages = json.loads(gh("api", api+"?per_page=100", "--paginate", "--slurp"))
        return [r for page in all_pages for r in page if r["tag_name"] == TAG]
    rows = existing()
    if not rows:
        with TemporaryDirectory() as work:
            folder = Path(work)
            for name, data in assets.items():
                (folder / name).write_bytes(data)
            (folder / "notes.md").write_bytes(notes)
            gh("release", "create", TAG, "--repo", REPO, "--verify-tag", "--draft",
               "--title", "H2KG 2.4.0", "--notes-file", str(folder / "notes.md"),
               *(str(folder / k) for k in assets))
        rows = existing()
    check(len(rows) == 1, "unique release required")
    record = rows[0]
    rid = str(record["id"])
    check(record["body"].replace("\r","").strip() == notes.decode().replace("\r","").strip(), "notes")
    if record["draft"]:
        validate(record, assets, True, lambda a: gh("api", api+"/assets/"+str(int(a["id"])), "-H", "Accept: application/octet-stream"))
        gh("api", "--method", "PATCH", api+"/"+rid, "-F", "draft=false", "-f", "make_latest=true")
    live = json.loads(gh("api", api+"/tags/"+TAG))
    check(str(live["id"]) == rid, "release identity")
    validate(live, assets, False, lambda a: read("https://github.com/"+REPO+"/releases/download/"+TAG+"/"+a["name"], a["size"]))


if __name__ == "__main__":
    main()
