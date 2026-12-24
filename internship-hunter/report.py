"""Shows a saved report as a card, and turns it into a file to download. Ready-made."""
import html

import streamlit as st

import mission

e = html.escape


def safe(text):
    return str(text).replace("$", "\\$")


def tone(value):
    return "#0E7A4E" if value >= 70 else "#B45309" if value >= 40 else "#B91C1C"


def fit_tone(value):
    """The colour of an item's bar. For some projects a high number is bad news, such as similarity to a rival."""
    return tone(100 - value if getattr(mission, "HIGH_FIT_IS_BAD", False) else value)


CSS = f"""<style>
.rc{{background:#fff;border:1px solid #DAE1EC;border-radius:18px;padding:22px;margin:4px 0 12px}}
.rc-top{{display:flex;gap:22px;align-items:center}}
.rc-ring{{flex:none;width:104px;height:104px;border-radius:50%;display:grid;place-items:center}}
.rc-ring div{{width:80px;height:80px;border-radius:50%;background:#fff;display:grid;place-items:center;text-align:center;line-height:1.1}}
.rc-ring b{{font-size:28px;font-weight:800}} .rc-ring span{{display:block;font-size:11px;color:#57667F;font-weight:700}}
.rc-score{{flex:none;width:118px;text-align:center}} .rc-score p{{margin:8px 0 0;font-size:12px;font-weight:700;color:#57667F;line-height:1.3}}
.rc-ring{{margin:0 auto}}
.rc .rc-title{{font-size:22px;font-weight:800;line-height:1.25;margin:0 0 4px}} .rc-head{{font-weight:700;margin:0 0 6px}}
.rc-sum{{color:#3B4A63;margin:0;font-size:15px}}
.rc-tiles{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:16px}}
.rc-tile{{background:#F5F7FB;border-radius:12px;padding:10px 14px}}
.rc-tile span,.rc-two b{{display:block;font-size:11.5px;font-weight:700;text-transform:uppercase;letter-spacing:.05em}}
.rc-tile span{{color:#57667F}} .rc-tile b{{font-size:16px}}
.rc-label{{font-size:13px;font-weight:800;letter-spacing:.07em;text-transform:uppercase;color:#57667F;margin:20px 0 4px}}
.rc-item{{background:#fff;border:1px solid #DAE1EC;border-radius:16px;padding:16px 18px;margin:10px 0}}
.rc-row{{display:flex;gap:12px;align-items:center}}
.rc-rank{{flex:none;width:30px;height:30px;border-radius:10px;background:{mission.ACCENT};color:#fff;display:grid;place-items:center;font-weight:800;font-size:14px}}
.rc-name{{font-weight:700;font-size:16.5px;flex:1;line-height:1.3}}
.rc-fit{{flex:none;width:150px;font-size:12px;color:#57667F;font-weight:700}}
.rc-bar{{height:7px;background:#E7EDFC;border-radius:7px;margin-top:4px}} .rc-bar i{{display:block;height:7px;border-radius:7px}}
.rc-facts{{color:#57667F;font-size:13.5px;margin:8px 0 10px}}
.rc-two{{display:grid;grid-template-columns:1fr 1fr;gap:10px}} .rc-two div{{border-radius:12px;padding:10px 12px;font-size:14px}}
.rc-good{{background:#E8F6EF}} .rc-watch{{background:#FDF1E0}} .rc-good b{{color:#0E7A4E}} .rc-watch b{{color:#A8530A}}
.rc-foot{{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-top:10px;font-size:13px}}
.rc-ok{{color:#0E7A4E;font-weight:700}} .rc-warn{{color:#A8530A;font-weight:700}} .rc-foot a{{color:#1D4ED8;font-weight:700;text-decoration:none}}
.step{{display:flex;gap:10px;align-items:flex-start;padding:5px 0;font-size:14px}}
.step i{{flex:none;font-style:normal;width:26px;height:26px;border-radius:8px;background:#E7EDFC;display:grid;place-items:center;font-size:13px}}
.step b{{display:block}} .step span{{color:#57667F;font-size:13px;word-break:break-word}}
.how{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:8px 0 18px}}
.how div{{background:#fff;border:1px solid #DAE1EC;border-radius:16px;padding:16px}}
.how i{{font-style:normal;font-size:24px}} .how b{{display:block;margin:6px 0 2px}} .how span{{color:#57667F;font-size:14px}}
@media(max-width:700px){{.rc-top{{flex-direction:column;align-items:flex-start}}.rc-two,.rc-tiles,.how{{grid-template-columns:1fr}}.rc-fit{{width:96px}}}}
</style>"""


def proof_html(item):
    """The line under an item that says how far to trust its link. Every item has one."""
    if not item["link"].startswith("http"):
        return ("<span class='rc-warn'>! No working link found. Search for the official page.</span>" if item.get("link_dropped")
                else "<span class='rc-warn'>! Link not confirmed: no source page for this one.</span>")
    label = "<span class='rc-ok'>✓ Found by search</span>" if item["verified"] else "<span class='rc-warn'>! Link not confirmed by a search</span>"
    if item.get("general"):
        label += "<span class='rc-warn'>! Opens a general page: look for this one there.</span>"
    return label + f"<a href='{e(item['link'])}' target='_blank' rel='noopener'>Open the source ↗</a>"


def card_html(report):
    """The report as HTML. The same markup is used on screen and in the downloaded page."""
    score, colour = report["score"], tone(report["score"])
    tiles = "".join(f"<div class='rc-tile'><span>{e(label)}</span><b>{e(value)}</b></div>"
                    for label, value in zip(mission.HIGHLIGHTS, report.get("highlights", [])))
    out = (f"<div class='rc'><div class='rc-top'><div class='rc-score'><div class='rc-ring' style='background:conic-gradient({colour} {score}%,#E7EDFC 0)'>"
           f"<div><b style='color:{colour}'>{score}</b><span>of 100</span></div></div><p>{e(mission.SCORE_LABEL)}</p></div>"
           f"<div><p class='rc-title'>{e(report['title'])}</p><p class='rc-head'>{e(report['headline'])}</p>"
           f"<p class='rc-sum'>{e(report['summary'])}</p></div></div>"
           + (f"<div class='rc-tiles'>{tiles}</div>" if tiles else "") + "</div>")
    if report["items"]:
        out += f"<div class='rc-label'>{e(mission.ITEMS_LABEL)}</div>"
    for number, item in enumerate(report["items"], 1):
        proof = proof_html(item)
        out += (f"<div class='rc-item'><div class='rc-row'><div class='rc-rank'>{number}</div><div class='rc-name'>{e(item['name'])}</div>"
                f"<div class='rc-fit'>{e(mission.FIT_LABEL)} {item['fit']}%<div class='rc-bar'><i style='width:{item['fit']}%;background:{fit_tone(item['fit'])}'></i></div></div></div>"
                + (f"<div class='rc-facts'>{e(item['facts'])}</div>" if item["facts"] else "<div class='rc-facts'></div>")
                + f"<div class='rc-two'><div class='rc-good'><b>{e(mission.GOOD_LABEL)}</b>{e(item['good'])}</div>"
                f"<div class='rc-watch'><b>{e(mission.WATCH_LABEL)}</b>{e(item['watch'])}</div></div>"
                + f"<div class='rc-foot'>{proof}</div>" + "</div>")
    return out


def render(report, key):
    st.markdown(card_html(report), unsafe_allow_html=True)
    if report["actions"]:
        done = sum(bool(st.session_state.get(f"{key}-action-{n}")) for n in range(len(report["actions"])))
        st.markdown(f"<div class='rc-label'>{e(mission.ACTIONS_LABEL)} · {done} of {len(report['actions'])} done</div>", unsafe_allow_html=True)
        for number, action in enumerate(report["actions"]):
            st.checkbox(safe(action), key=f"{key}-action-{number}")
    if report["sources"]:
        with st.expander(f"Sources it read ({len(report['sources'])})"):
            for source in report["sources"]:
                st.markdown(f"- [{safe(source['title'] or source['url'])}]({source['url']})")
    first, second, _ = st.columns([1, 1, 2])
    first.download_button("⬇ Download as a page", to_html(report), file_name="report.html", mime="text/html",
                          key=f"{key}-html", use_container_width=True)
    second.download_button("⬇ Download as text", to_markdown(report), file_name="report.md",
                           key=f"{key}-md", use_container_width=True)


def to_markdown(report):
    lines = [f"# {report['title']}", "", f"**{report['headline']}**", "",
             f"{mission.SCORE_LABEL}: {report['score']} / 100", "", report["summary"], ""]
    lines += [f"- {label}: {value}" for label, value in zip(mission.HIGHLIGHTS, report.get("highlights", []))]
    lines += ["", f"## {mission.ITEMS_LABEL}", ""]
    for number, item in enumerate(report["items"], 1):
        lines += [f"### {number}. {item['name']} ({mission.FIT_LABEL} {item['fit']}%)", item["link"], item["facts"], "",
                  f"- {mission.GOOD_LABEL}: {item['good']}", f"- {mission.WATCH_LABEL}: {item['watch']}", ""]
    lines += [f"## {mission.ACTIONS_LABEL}", ""] + [f"- [ ] {action}" for action in report["actions"]]
    lines += ["", f"Made by {mission.NAME}, an AI agent built by {mission.BUILDER}. Check every fact before you rely on it."]
    return "\n".join(lines)


def to_html(report):
    actions = "".join(f"<li>{e(a)}</li>" for a in report["actions"])
    return (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>"
            f"<title>{e(report['title'])}</title>{CSS}<style>body{{font-family:system-ui,'Segoe UI',sans-serif;background:#F5F7FB;color:#0A1F44;margin:0;line-height:1.55}}"
            f"main{{max-width:780px;margin:0 auto;padding:32px 20px 64px}}p{{margin:0}}li{{margin:6px 0}}footer{{color:#57667F;font-size:14px;margin-top:32px}}</style></head>"
            f"<body><main>{card_html(report)}<div class='rc-label'>{e(mission.ACTIONS_LABEL)}</div><ul>{actions}</ul>"
            f"<footer>Made by {e(mission.NAME)} {e(mission.AVATAR)}, an AI agent built by {e(mission.BUILDER)}. Check every fact before you rely on it.</footer></main></body></html>")
