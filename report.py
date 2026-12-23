"""Shows a saved report as a card, and turns it into a file to download. Ready-made."""
import html

import streamlit as st

import mission


def safe(text):
    return str(text).replace("$", "\\$")


def render(report, key):
    with st.container(border=True):
        left, right = st.columns([3, 1])
        left.markdown(f"### {safe(report['title'])}")
        left.markdown(f"**{safe(report['headline'])}**")
        left.write(safe(report["summary"]))
        right.metric(mission.SCORE_LABEL, f"{report['score']} / 100")
        right.progress(report["score"] / 100)
        if report["items"]:
            st.markdown(f"#### {mission.ITEMS_LABEL}")
        for number, item in enumerate(report["items"], 1):
            with st.container(border=True):
                main, side = st.columns([4, 1])
                proof = ":green[✓ found by search]" if item["verified"] else ":orange[link not confirmed by a search]"
                main.markdown(f"**{number}. {safe(item['name'])}** &nbsp; {proof}")
                if item["facts"]:
                    main.caption(safe(item["facts"]))
                main.markdown(f"**{mission.GOOD_LABEL}:** {safe(item['good'])}")
                main.markdown(f"**{mission.WATCH_LABEL}:** {safe(item['watch'])}")
                side.progress(item["fit"] / 100, text=f"{mission.FIT_LABEL} {item['fit']}%")
                if item["link"].startswith("http"):
                    side.link_button("Open", item["link"], use_container_width=True)
        if report["actions"]:
            st.markdown(f"#### {mission.ACTIONS_LABEL}")
            for number, action in enumerate(report["actions"]):
                st.checkbox(safe(action), key=f"{key}-action-{number}")
        if report["sources"]:
            with st.expander(f"Sources it read ({len(report['sources'])})"):
                for source in report["sources"]:
                    st.markdown(f"- [{safe(source['title'] or source['url'])}]({source['url']})")
        first, second, _ = st.columns([1, 1, 2])
        first.download_button("Download as a page", to_html(report), file_name="report.html", mime="text/html",
                              key=f"{key}-html", use_container_width=True)
        second.download_button("Download as text", to_markdown(report), file_name="report.md",
                               key=f"{key}-md", use_container_width=True)


def to_markdown(report):
    lines = [f"# {report['title']}", "", f"**{report['headline']}**", "",
             f"{mission.SCORE_LABEL}: {report['score']} / 100", "", report["summary"], "", f"## {mission.ITEMS_LABEL}", ""]
    for number, item in enumerate(report["items"], 1):
        lines += [f"### {number}. {item['name']} ({mission.FIT_LABEL} {item['fit']}%)", item["link"], item["facts"], "",
                  f"- {mission.GOOD_LABEL}: {item['good']}", f"- {mission.WATCH_LABEL}: {item['watch']}", ""]
    lines += [f"## {mission.ACTIONS_LABEL}", ""] + [f"- [ ] {action}" for action in report["actions"]]
    lines += ["", f"Made by {mission.NAME}, an AI agent built by {mission.BUILDER}. Check every fact before you rely on it."]
    return "\n".join(lines)


def to_html(report):
    e = html.escape
    items = "".join(
        f"<div class='item'><div class='row'><b>{n}. {e(i['name'])}</b><span class='fit'>{e(mission.FIT_LABEL)} {i['fit']}%</span></div>"
        f"<div class='bar'><i style='width:{i['fit']}%'></i></div><p class='facts'>{e(i['facts'])}</p>"
        f"<p><b>{e(mission.GOOD_LABEL)}:</b> {e(i['good'])}</p><p><b>{e(mission.WATCH_LABEL)}:</b> {e(i['watch'])}</p>"
        + (f"<a href='{e(i['link'])}'>{e(i['link'])}</a>" if i["link"].startswith("http") else "") + "</div>"
        for n, i in enumerate(report["items"], 1))
    actions = "".join(f"<li>{e(a)}</li>" for a in report["actions"])
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(report['title'])}</title><style>
body{{font-family:system-ui,'Segoe UI',sans-serif;background:#F5F7FB;color:#0A1F44;margin:0;line-height:1.55}}
main{{max-width:760px;margin:0 auto;padding:32px 20px 64px}}
.top{{display:flex;gap:20px;align-items:flex-start;justify-content:space-between}}
.score{{flex:none;text-align:center;background:{mission.ACCENT};color:#fff;border-radius:16px;padding:14px 18px}}
.score b{{display:block;font-size:30px}} h1{{margin:0 0 6px;font-size:28px}} h2{{margin:32px 0 10px;font-size:19px}}
.item{{background:#fff;border:1px solid #DAE1EC;border-radius:14px;padding:16px;margin:10px 0}} .item p{{margin:6px 0}}
.row{{display:flex;justify-content:space-between;gap:12px}} .fit{{color:#57667F;font-size:14px;white-space:nowrap}}
.bar{{height:6px;background:#E7EDFC;border-radius:6px;margin:8px 0}} .bar i{{display:block;height:6px;border-radius:6px;background:{mission.ACCENT}}}
.facts,footer{{color:#57667F;font-size:14px}} a{{color:#1D4ED8;word-break:break-all;font-size:14px}} li{{margin:6px 0}} footer{{margin-top:36px}}
</style></head><body><main>
<div class="top"><div><h1>{e(report['title'])}</h1><p><b>{e(report['headline'])}</b></p></div>
<div class="score"><b>{report['score']}</b>{e(mission.SCORE_LABEL)}</div></div>
<p>{e(report['summary'])}</p><h2>{e(mission.ITEMS_LABEL)}</h2>{items}<h2>{e(mission.ACTIONS_LABEL)}</h2><ul>{actions}</ul>
<footer>Made by {e(mission.NAME)} {e(mission.AVATAR)}, an AI agent built by {e(mission.BUILDER)}. Check every fact before you rely on it.</footer>
</main></body></html>"""
