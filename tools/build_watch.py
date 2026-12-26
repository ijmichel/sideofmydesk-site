#!/usr/bin/env python3
"""Build the signup page for each video, plus the list page at /watch/.

A page needs only a video's title and link:

    python3 tools/build_watch.py add --title "My video" --url https://youtu.be/VIDEO_ID

That saves the video in tools/watch/videos.json, then rebuilds every page and the sitemap.
A summary, talking points and links can be added in that file. "build" rebuilds without adding.
"""
import argparse
import json
import re
from dataclasses import dataclass, field
from datetime import date
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import parse_qs, urlparse

import build_sitemap

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "tools" / "watch"
OUTPUT = ROOT / "watch"
SITE = "https://sideofmydesk.com"
DESCRIPTION_LIMIT = 158
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")

PLAY_ICON = ('<svg viewBox="0 0 84 84" aria-hidden="true"><circle cx="42" cy="42" r="42"/>'
             '<path d="M34 26l26 16-26 16z" fill="#f07828"/></svg>')
# Swaps the poster for the player only after a click, so nothing loads from YouTube before that.
PLAYER_SCRIPT = """<script>
{
const player = document.querySelector('.player');
player.addEventListener('click', event => {
  if (event.metaKey || event.ctrlKey || event.shiftKey || player.querySelector('iframe')) return;
  event.preventDefault();
  const frame = document.createElement('iframe');
  frame.src = 'https://www.youtube-nocookie.com/embed/' + player.dataset.video + '?autoplay=1&rel=0';
  frame.title = player.dataset.title;
  frame.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
  frame.referrerPolicy = 'strict-origin-when-cross-origin';
  player.append(frame);
});
}
</script>
"""


@dataclass(frozen=True)
class Video:
    """One video and what its page says about it."""

    id: str
    title: str
    slug: str
    summary: str = ""
    published: str = ""
    seconds: int = 0
    points: list[str] = field(default_factory=list)
    links: list[dict[str, str]] = field(default_factory=list)

    @property
    def page_url(self) -> str:
        return f"{SITE}/watch/{self.slug}/"

    @property
    def youtube_url(self) -> str:
        return f"https://www.youtube.com/watch?v={self.id}"

    @property
    def thumbnail(self) -> str:
        return f"https://i.ytimg.com/vi/{self.id}/maxresdefault.jpg"

    @property
    def length(self) -> str:
        return f"{self.seconds // 60}:{self.seconds % 60:02d}" if self.seconds else ""


def video_id(url: str) -> str:
    """Return the video id from any YouTube link: watch, youtu.be, shorts or embed."""
    parts = urlparse(url)
    host = (parts.hostname or "").removeprefix("www.").removeprefix("m.")
    if host == "youtu.be":
        found = parts.path.lstrip("/")
    elif host in {"youtube.com", "youtube-nocookie.com"}:
        found = parse_qs(parts.query).get("v", [parts.path.rstrip("/").split("/")[-1]])[0]
    else:
        found = ""
    if not VIDEO_ID.fullmatch(found):
        raise ValueError(f"Not a YouTube video link: {url}")
    return found


def slugify(title: str) -> str:
    """Return a short address made from the first words of a title."""
    words = re.sub(r"[^a-z0-9]+", " ", title.split(" | ")[0].lower().replace("'", "")).split()
    return "-".join(words[:9])


def shorten(text: str, limit: int = DESCRIPTION_LIMIT) -> str:
    """Cut text at a word so search results show it whole."""
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


def json_ld(data: dict) -> str:
    """Return structured data that is safe inside a script tag."""
    body = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{body}</script>\n'


def render_card(video: Video) -> str:
    detail = f'<span class="fine">{video.length} video</span>' if video.length else ""
    return (f'<li><a href="/watch/{video.slug}/"><h3>{escape(video.title)}</h3>{detail}</a></li>\n')


def render_layout(**values: str) -> str:
    return Template((SOURCE / "layout.html").read_text(encoding="utf-8")).substitute(
        {"head": "", "script": "", "og_type": "website"} | values)


def signup() -> str:
    return (SOURCE / "signup.html").read_text(encoding="utf-8")


def render_video(video: Video, others: list[Video]) -> str:
    """Return the page for one video: the video, the signup, then what it covers."""
    title = escape(video.title)
    summary = video.summary or f"Watch {video.title}, and get the free Claude Code Starter Pack by email."
    points = "".join(f"<li>{escape(point)}</li>\n" for point in video.points)
    links = "".join(f'<a href="{escape(link["url"])}">{escape(link["label"])}</a>\n' for link in video.links)
    covered = (f'<div><h2>In this video</h2><ul class="points">\n{points}</ul>\n{links}</div>\n'
               if points or links else "")
    more = "".join(render_card(other) for other in others)
    more_band = (f'<section class="band"><div class="wrap"><h2>More videos</h2>'
                 f'<ul class="videos">\n{more}</ul></div></section>\n' if more else "")
    main = f"""<div class="wrap top">
<div><h1>{title}</h1><p class="lede">{escape(summary)}</p></div>
<div class="pair">
<a class="player" href="{video.youtube_url}" data-video="{video.id}" data-title="{title}">{PLAY_ICON}<span>Watch the video{f' ({video.length})' if video.length else ''}</span></a>
{signup()}</div>
</div>
<section class="band"><div class="wrap cols">
{covered}<div><h2>Want this set up for your team?</h2><p class="muted">I set up Claude Code and small automations for businesses, and nothing goes out until you approve it.</p><a class="button" href="/services/">See services</a></div>
</div></section>
{more_band}"""
    data = {"@context": "https://schema.org", "@type": "VideoObject", "name": video.title,
            "description": summary, "thumbnailUrl": [video.thumbnail],
            "embedUrl": f"https://www.youtube.com/embed/{video.id}", "url": video.page_url}
    if video.published:
        data["uploadDate"] = f"{video.published}T00:00:00Z"
    if video.seconds:
        data["duration"] = f"PT{video.seconds // 60}M{video.seconds % 60}S"
    return render_layout(title=title, description=escape(shorten(summary)), url=video.page_url,
                         image=video.thumbnail, og_type="video.other", head=json_ld(data), main=main,
                         script=PLAYER_SCRIPT, nav_url="/watch/", nav_label="All videos")


def render_index(videos: list[Video]) -> str:
    """Return /watch/, the one address to say out loud or put on the channel."""
    cards = "".join(render_card(video) for video in videos)
    main = f"""<div class="wrap top">
<div class="pair">
<div><h1>Came from one of my videos? The free pack is here.</h1><p class="lede">I&rsquo;m Ian Michel, a software engineer. I test AI coding tools and share what I&rsquo;d ship, in AI At The Edge and the Sunday email.</p></div>
{signup()}</div>
</div>
<section class="band"><div class="wrap"><h2>Watch and read more</h2><ul class="videos">
{cards}</ul></div></section>
<section class="band"><div class="wrap cols">
<div><h2>Daily AI news in under a minute</h2><p class="muted">New Shorts go up on the AI At The Edge channel.</p><a class="button" href="https://www.youtube.com/@aiattheedge/shorts">Watch the Shorts</a></div>
<div><h2>Want this set up for your team?</h2><p class="muted">I set up Claude Code and small automations for businesses, and nothing goes out until you approve it.</p><a class="button" href="/services/">See services</a></div>
</div></section>
"""
    description = ("Get the free Claude Code Starter Pack: 10 hooks, skills and settings to paste into a "
                   "project, plus the videos behind it from AI At The Edge.")
    return render_layout(title="Videos and the free Claude Code Starter Pack", description=description,
                         url=f"{SITE}/watch/", image=f"{SITE}/assets/previews/watch.png", main=main,
                         nav_url="/services/", nav_label="Services")


def load() -> list[Video]:
    records = json.loads((SOURCE / "videos.json").read_text(encoding="utf-8"))
    return sorted((Video(**record) for record in records), key=lambda video: video.published, reverse=True)


def add(title: str, url: str, summary: str, published: str) -> None:
    """Save a new video at the top of the list."""
    path = SOURCE / "videos.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    new = {"id": video_id(url), "slug": slugify(title), "title": title, "summary": summary, "published": published}
    if any(new["id"] == record["id"] or new["slug"] == record["slug"] for record in records):
        raise ValueError(f"Already listed: {title}")
    path.write_text(json.dumps([new, *records], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build() -> None:
    """Write every page, the stylesheet and the sitemap."""
    videos = load()
    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / "style.css").write_text((SOURCE / "style.css").read_text(encoding="utf-8"), encoding="utf-8")
    (OUTPUT / "index.html").write_text(render_index(videos), encoding="utf-8")
    for video in videos:
        folder = OUTPUT / video.slug
        folder.mkdir(exist_ok=True)
        others = [other for other in videos if other.id != video.id][:4]
        (folder / "index.html").write_text(render_video(video, others), encoding="utf-8")
    print(f"watch: {len(videos)} videos")
    build_sitemap.main()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="rebuild every page")
    new = commands.add_parser("add", help="add a video, then rebuild")
    new.add_argument("--title", required=True)
    new.add_argument("--url", required=True)
    new.add_argument("--summary", default="")
    new.add_argument("--published", default=date.today().isoformat(), help="YYYY-MM-DD")
    args = parser.parse_args()
    if args.command == "add":
        add(args.title, args.url, args.summary, args.published)
    build()


if __name__ == "__main__":
    main()
