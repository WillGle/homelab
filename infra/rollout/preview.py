"""Render four states using the installed Alertmanager binary. No email is sent."""

import json
import shlex
from watch import BASE, remote

folder = BASE / "infra/ansible/playbooks/files/monitoring/templates"
tpl = (folder / "plank-email.tmpl").read_text()
data = json.loads((folder / "plank-email.example.json").read_text())
node = "pve-hp-ryzen"
cmd = [
    "set -eu",
    "d=$(mktemp -d)",
    'trap \'rm -f "$d/email.tmpl" "$d/sample.json"; rmdir "$d"\' EXIT',
    "printf %s " + shlex.quote(tpl) + ' >"$d/email.tmpl"',
]
for drill in (False, True):
    for status in ("firing", "resolved"):
        a = data["alerts"][0]
        a["status"] = data["status"] = status
        a["endsAt"] = "2026-12-11T02:19:00Z"
        a["labels"]["job"] = data["commonLabels"]["job"] = (
            "kepler-drill" if drill else "public"
        )
        data["commonAnnotations"] = a["annotations"]
        cmd.append("printf %s " + shlex.quote(json.dumps(data)) + ' >"$d/sample.json"')
        for template in ("subject", "html"):
            cmd.append(
                'amtool template render --template.glob="$d/email.tmpl" --template.type='
                + ("html" if template == "html" else "text")
                + ' --template.data="$d/sample.json" --template.text='
                + shlex.quote('{{ template "plank.email.' + template + '" . }}')
                + (' | grep -q "09:16 ICT"' if template == "html" else "")
            )
            cmd.append("echo")
print(remote(node, "\n".join(cmd)))
