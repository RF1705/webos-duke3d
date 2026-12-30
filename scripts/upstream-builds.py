"""Find new stable NNBuild tags and skip IPKs already available in Actions."""
import json
import re
import subprocess
import sys
from pathlib import Path


def pending(refs, baseline, available):
    def version(tag):
        return tuple(map(int, tag[1:].split(".")))

    tags = {}
    for line in refs.splitlines():
        match = re.fullmatch(r"([0-9a-f]{40})\s+refs/tags/(n\d+\.\d+\.\d+)(\^\{\})?", line)
        if match:
            sha, tag, peeled = match.groups()
            if peeled or tag not in tags:
                tags[tag] = sha
    if baseline not in tags:
        raise ValueError("Pinned NNBuild tag missing upstream")
    return [dict(tag=tag, rev=tags[tag]) for tag in sorted(tags, key=version)
            if version(tag) > version(baseline) and f"nnbuild-webos-{tag}" not in available]


if __name__ == "__main__":
    script = Path("scripts/build-nnbuild.sh").read_text()
    baseline = re.search(r"^source_tag=(n[0-9.]+)$", script, re.M)[1]
    refs = subprocess.check_output(
        ["git", "ls-remote", "--tags", "https://github.com/aabluedragon/nnbuild.git"],
        text=True)
    print(json.dumps(pending(refs, baseline, set(sys.stdin.read().splitlines()))))
