"""Build Mihomo classical providers from the repository's Loon rule lists."""

import ipaddress
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADER = "# Generated from Loon/ios_rule_script by scripts/generate_clash_rules.py"


def convert(line):
    kind, value, *options = (field.strip() for field in line.split(","))
    kind = kind.upper()
    if not value:
        raise ValueError("missing rule value")

    if kind in {"IP-CIDR", "IP-CIDR6"}:
        network = ipaddress.ip_network(value)
        if network.version != (6 if kind == "IP-CIDR6" else 4):
            raise ValueError(f"wrong address family for {kind}")
        if options and options != ["no-resolve"]:
            raise ValueError("only no-resolve is supported after a CIDR")
        return ",".join([kind, str(network), *options])

    if options:
        raise ValueError("expected type,value without a policy")
    if kind in {"DOMAIN", "DOMAIN-SUFFIX"}:
        if kind == "DOMAIN-SUFFIX":
            value = value.removeprefix(".")
        value = value.removesuffix(".").encode("idna").decode("ascii").lower()
        if not value or any(c.isspace() or c in "/*:," for c in value):
            raise ValueError("expected a domain name")
    elif kind == "DOMAIN-KEYWORD":
        value = value.lower()
    elif kind != "PROCESS-NAME":
        raise ValueError(f"unsupported rule type {kind}")
    return f"{kind},{value}"


def render(source, relative):
    rules = {}
    for number, text in enumerate(source.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = text.strip()
        if not line or line.startswith(("#", ";", "//")):
            continue
        if line.partition(",")[0].strip().upper() == "USER-AGENT":
            print(f"::warning file={relative.as_posix()},line={number}::"
                  "Skipped USER-AGENT (no equivalent Mihomo rule)", file=sys.stderr)
            continue
        try:
            rules[convert(line)] = None
        except ValueError as error:
            raise ValueError(f"{relative}:{number}: {error}") from error

    print(f"{relative}: {len(rules)} rules")
    if not rules:
        return HEADER + "\npayload: []\n"
    return HEADER + "\npayload:\n" + "".join(
        f"  - {json.dumps(rule, ensure_ascii=False)}\n" for rule in rules
    )


def generate(root):
    inputs = root / "Loon/ios_rule_script"
    outputs = root / "clash/ios_rule_script"
    # Validate all lists before replacing any previously published files.
    generated = {}
    for source in sorted(inputs.rglob("*.list")):
        path = outputs / source.relative_to(inputs).with_suffix(".yaml")
        generated[path] = render(source, source.relative_to(root))

    outputs.mkdir(parents=True, exist_ok=True)
    for path, content in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    for path in outputs.rglob("*.yaml"):
        if path not in generated and path.read_text(encoding="utf-8").startswith(HEADER):
            path.unlink()


if __name__ == "__main__":
    try:
        generate(ROOT)
    except ValueError as error:
        sys.exit(str(error))
