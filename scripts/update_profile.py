import html
import json
import os
import re
import urllib.request
from datetime import datetime, timezone

USER = "Namangoel1904"
TOKEN = os.environ["GITHUB_TOKEN"]

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
    pullRequests(states: MERGED) {
      totalCount
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "bg": "#0C0E12",
        "border": "#22262E",
        "dots": "#1C2028",
        "divider": "#1E222A",
        "card_bg": "#13161C",
        "card_border": "#222730",
        "bar_bg": "#181C22",
        "tag": "#6B7280",
        "val": "#F3F4F6",
        "accent": "#4ADE80",
        "lang_name": "#D1D5DB",
        "lang_pct": "#6B7280",
    },
    "light": {
        "bg": "#F8F9FA",
        "border": "#D0D7DE",
        "dots": "#DCE2E8",
        "divider": "#E5E9EF",
        "card_bg": "#FFFFFF",
        "card_border": "#D8DEE4",
        "bar_bg": "#E5E9EF",
        "tag": "#6B7280",
        "val": "#111827",
        "accent": "#16A34A",
        "lang_name": "#1F2937",
        "lang_pct": "#6B7280",
    },
}


def fetch_graphql():
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": USER}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "profile-telemetry",
        },
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode())
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def build_telemetry_svg(user_data, theme="dark"):
    t = THEMES[theme]
    contributions = user_data["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    merged_prs = user_data["pullRequests"]["totalCount"]
    repos = user_data["repositories"]
    public_repos = repos["totalCount"]
    total_stars = sum(r["stargazerCount"] for r in repos["nodes"])

    lang_bytes = {}
    lang_colors = {}
    for repo in repos["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or t["tag"]
            lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]
            lang_colors[name] = color

    top_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:5]
    total_bytes = sum(size for _, size in top_langs)

    bar_width = 828.0
    bar_segments = []
    legend_items = []
    cursor_x = 36.0

    for idx, (name, size) in enumerate(top_langs):
        pct = (size / total_bytes * 100) if total_bytes else 0.0
        seg_w = (size / total_bytes * bar_width) if total_bytes else 0.0
        color = html.escape(lang_colors[name])
        safe_name = html.escape(name)

        bar_segments.append(
            f'<rect x="{cursor_x:.2f}" y="156" width="{seg_w:.2f}" height="8" fill="{color}" />'
        )
        cursor_x += seg_w

        lx = 36 + idx * 168
        legend_items.append(
            f'<circle cx="{lx + 4}" cy="182" r="3.5" fill="{color}" />'
            f'<text x="{lx + 14}" y="186" class="mono lang-name">{safe_name} '
            f'<tspan class="lang-pct">{pct:.1f}%</tspan></text>'
        )

    synced_date = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")

    metrics = [
        (f"{contributions:,}", "CONTRIBUTIONS (1Y)"),
        (f"{merged_prs:,}", "MERGED PRS"),
        (f"{total_stars:,}", "PUBLIC STARS"),
        (f"{public_repos:,}", "PUBLIC REPOS"),
    ]

    stat_cards = []
    for idx, (val, label) in enumerate(metrics):
        x = 36 + idx * 211
        accent_class = "val-accent" if idx == 0 else "val"
        stat_cards.append(
            f'<rect x="{x}" y="62" width="195" height="62" rx="6" fill="{t["card_bg"]}" stroke="{t["card_border"]}" />'
            f'<text x="{x + 16}" y="94" class="sans {accent_class}">{val}</text>'
            f'<text x="{x + 16}" y="113" class="mono label">{label}</text>'
        )

    return f"""<svg width="900" height="208" viewBox="0 0 900 208" fill="none" xmlns="http://www.w3.org/2000/svg">
  <style>
    .bg {{ fill: {t["bg"]}; }}
    .border {{ stroke: {t["border"]}; stroke-width: 1; }}
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
    .sans {{ font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif; }}
    .tag {{ fill: {t["tag"]}; font-size: 11px; letter-spacing: 0.12em; }}
    .label {{ fill: {t["tag"]}; font-size: 10px; letter-spacing: 0.08em; }}
    .val {{ fill: {t["val"]}; font-size: 22px; font-weight: 700; letter-spacing: -0.02em; }}
    .val-accent {{ fill: {t["accent"]}; font-size: 22px; font-weight: 700; letter-spacing: -0.02em; }}
    .lang-name {{ fill: {t["lang_name"]}; font-size: 11px; }}
    .lang-pct {{ fill: {t["lang_pct"]}; font-size: 11px; }}
  </style>

  <defs>
    <pattern id="dots" x="0" y="0" width="20" height="20" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="0.9" fill="{t["dots"]}" />
    </pattern>
    <clipPath id="bar-clip">
      <rect x="36" y="156" width="828" height="8" rx="4" />
    </clipPath>
  </defs>

  <rect x="0.5" y="0.5" width="899" height="207" rx="10" class="bg border" />
  <rect x="1" y="1" width="898" height="206" rx="10" fill="url(#dots)" />

  <text x="36" y="34" class="mono tag">TELEMETRY // LIVE METRICS</text>
  <text x="864" y="34" text-anchor="end" class="mono tag">SYNCED {synced_date}</text>
  <line x1="36" y1="48" x2="864" y2="48" stroke="{t["divider"]}" stroke-width="1" />

  {"".join(stat_cards)}

  <text x="36" y="146" class="mono label">TOP LANGUAGES (NON-FORK PUBLIC REPOS)</text>
  <rect x="36" y="156" width="828" height="8" rx="4" fill="{t["bar_bg"]}" />
  <g clip-path="url(#bar-clip)">
    {"".join(bar_segments)}
  </g>
  {"".join(legend_items)}
</svg>
"""


def update_activity_log():
    url = f"https://api.github.com/users/{USER}/events/public"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "User-Agent": "profile-pulse",
        },
    )
    with urllib.request.urlopen(req) as resp:
        events = json.loads(resp.read().decode())

    lines = []
    for ev in events:
        etype = ev.get("type")
        repo = ev.get("repo", {}).get("name", "")
        if repo == f"{USER}/{USER}":
            continue
        date = ev.get("created_at", "")[:10]

        if etype == "PushEvent":
            commits = len(ev.get("payload", {}).get("commits", []))
            lines.append(f"{date}  PUSH    {repo} ({commits} commit{'s' if commits != 1 else ''})")
        elif etype == "PullRequestEvent":
            action = ev.get("payload", {}).get("action", "")
            num = ev.get("payload", {}).get("number", "")
            lines.append(f"{date}  PR #{num:<3} {action.upper()} in {repo}")
        elif etype == "IssuesEvent":
            action = ev.get("payload", {}).get("action", "")
            num = ev.get("payload", {}).get("issue", {}).get("number", "")
            lines.append(f"{date}  ISSUE   {action.upper()} #{num} in {repo}")

        if len(lines) >= 5:
            break

    block = "```text\n" + ("\n".join(lines) if lines else "No recent public events.") + "\n```"

    with open("README.md", "r", encoding="utf-8") as f:
        content = f.read()

    updated = re.sub(
        r"<!-- PULSE:START -->.*?<!-- PULSE:END -->",
        f"<!-- PULSE:START -->\n{block}\n<!-- PULSE:END -->",
        content,
        flags=re.DOTALL,
    )

    with open("README.md", "w", encoding="utf-8") as f:
        f.write(updated)


def main():
    os.makedirs("assets", exist_ok=True)
    user_data = fetch_graphql()

    with open("assets/telemetry.svg", "w", encoding="utf-8") as f:
        f.write(build_telemetry_svg(user_data, theme="dark"))

    with open("assets/telemetry-light.svg", "w", encoding="utf-8") as f:
        f.write(build_telemetry_svg(user_data, theme="light"))

    update_activity_log()


if __name__ == "__main__":
    main()
