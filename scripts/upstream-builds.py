"""Select the highest published stable upstream release above the webOS tags."""
import json
import re
import subprocess


def latest(tags, releases):
    def numbers(value):
        return tuple(map(int, value.split(".")))

    floor = max((numbers(t[9:]) for t in tags if re.fullmatch(r"nnbuild-v[0-9]+\.[0-9]+\.[0-9]+", t)), default=(1, 0, 99))
    return max((r["tag_name"] for r in releases if not r["draft"] and not r["prerelease"]
                and r["published_at"] and re.fullmatch(r"n[0-9]+\.[0-9]+\.[0-9]+", r["tag_name"])
                and numbers(r["tag_name"][1:]) > floor), key=lambda t: numbers(t[1:]), default=None)


def api(path):
    pages = json.loads(subprocess.check_output(["gh", "api", "--paginate", "--slurp", path]))
    return [item for page in pages for item in page]


if __name__ == "__main__":
    import os
    repo = os.environ["GITHUB_REPOSITORY"]
    tags = [t["name"] for t in api(f"repos/{repo}/tags?per_page=100")]
    tags.extend(r["tag_name"] for r in api(f"repos/{repo}/releases?per_page=100"))
    tag = latest(tags, api("repos/aabluedragon/nnbuild/releases?per_page=100"))
    builds = []
    if tag:
        ref = f"refs/tags/{tag}"
        lines = subprocess.check_output(["git", "ls-remote", "--tags", "https://github.com/aabluedragon/nnbuild.git",
                                         ref, ref + "^{}"], text=True).splitlines()
        refs = {name: sha for sha, name in (line.split() for line in lines)}
        builds.append(dict(tag=tag, rev=refs.get(ref + "^{}", refs[ref])))
    print(json.dumps(builds))
