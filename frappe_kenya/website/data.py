"""Website content kept as records in the desk, so it changes without a code change.

The community's details (Community Details), the fixed pages (Community Page) and the apps
(Community App) are this app's records. Events, speakers, hosts, venues and sponsors are Buzz
records (Buzz Event, Speaker Profile, Event Host, Event Venue, Event Sponsor), entered once in Buzz.
build.py holds only the layout. Saving, deleting or renaming one queues a rebuild of the Builder
pages, so the site shows the change within a minute or so.
"""

import hashlib
import os
import re
import time
from datetime import datetime, timedelta
from functools import lru_cache
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import frappe
from frappe import _

APP = "frappe_kenya"
APP_FILES = f"/assets/{APP}/"
REBUILD_JOB = "frappe_kenya_rebuild"
EVENT_HUB = "events"
MOVED_KEY = "frappe_kenya_upcoming_events"


# ---------------------------------------------------------------- rebuilding


# Set by every save that should rebuild the site. A save during a running build cannot queue a
# second job (the queue keeps one rebuild job at a time), so the running job checks this when it
# finishes and builds again: a quick run of saves never leaves the pages behind.
REBUILD_WANTED = "frappe_kenya_rebuild_wanted"


def queue_rebuild():
	# Install and migrate rebuild the site themselves once they finish (see hooks.py).
	if frappe.flags.in_install or frappe.flags.in_migrate or frappe.flags.in_patch or frappe.flags.in_test:
		return
	# After the commit, so the build that picks up the flag sees the saved record.
	frappe.db.after_commit.add(request_rebuild)


def request_rebuild():
	frappe.cache.set_value(REBUILD_WANTED, 1)
	frappe.enqueue(
		"frappe_kenya.website.data.rebuild_job",
		queue="short",
		job_id=REBUILD_JOB,
		deduplicate=True,  # many saves in a row (say, a data import) still make one job
	)


def rebuild_job():
	from frappe_kenya.website import build

	# Bounded, so a record saved over and over cannot keep the worker busy for good; the next save
	# after that queues a fresh job.
	for _ in range(5):
		frappe.cache.delete_value(REBUILD_WANTED)
		build.run()
		frappe.db.commit()
		# A visitor's request that began before the commit can put the old page back in the page
		# cache after run() cleared it. Clear again once such requests are done.
		time.sleep(5)
		build.clear_caches()
		if not frappe.cache.get_value(REBUILD_WANTED):
			break


def upcoming_signature():
	return ",".join(sorted(e.name for e in events() if e.upcoming))


def rebuild_if_events_moved():
	"""Hourly: rebuild when an event has ended since the last build, so it moves to past events."""
	if frappe.db.get_default(MOVED_KEY) != upcoming_signature():
		queue_rebuild()


def remember_upcoming():
	frappe.db.set_default(MOVED_KEY, upcoming_signature())


def add_redirect(old_route, target):
	"""Permanently redirect a page's old address, e.g. after its event was renamed or deleted."""
	old_route = (old_route or "").strip("/")
	if not old_route:
		return
	website = frappe.get_single("Website Settings")
	# Point earlier redirects at the old address straight to the new target, so there are no chains,
	# and drop any redirect away from the target itself, which would loop.
	for row in website.route_redirects:
		if row.target == f"/{old_route}":
			row.target = target
	website.route_redirects = [r for r in website.route_redirects if r.source not in (old_route, target.strip("/"))]
	website.append("route_redirects", {"source": old_route, "target": target, "redirect_http_status": 301})
	website.save(ignore_permissions=True)


# ---------------------------------------------------------------- the community


def lines(text):
	return [line.strip() for line in (text or "").splitlines() if line.strip()]


def paragraphs(text):
	return [p.strip() for p in re.split(r"\n\s*\n", text or "") if p.strip()]


def menu(rows):
	"""[(label, link, [(label, link), …])]: the main menu, each item with the items Shown Under it.
	An item Shown Under a label that is not in the menu stays on its own."""
	tops = [r for r in rows if not (r.get("shown_under") or "").strip()]
	labels = {r.label.strip().lower() for r in tops}
	under = {}
	for r in rows:
		parent = (r.get("shown_under") or "").strip().lower()
		if parent and parent in labels:
			under.setdefault(parent, []).append((r.label, r.link))
		elif parent:
			tops.append(r)  # its parent is gone: keep it reachable
	tops.sort(key=lambda r: r.idx)
	return [(r.label, r.link, under.get(r.label.strip().lower(), [])) for r in tops]


def details():
	"""The community's details from the Community Details record, with the forms the pages need."""
	doc = frappe.get_cached_doc("Community Details")
	return frappe._dict(
		name=doc.community_name,
		short_name=doc.short_name or doc.community_name,
		tagline=doc.tagline or "",
		footer_blurb=doc.footer_blurb,
		description=doc.description,
		logo=doc.logo or None,
		logo_on_dark=doc.logo_on_dark or doc.logo or None,
		show_name=bool(doc.show_name_in_header),
		favicon=doc.favicon or None,
		share_image=doc.share_image or None,
		email=doc.email or None,
		phone=doc.phone or None,
		city=doc.city,
		country=doc.country,
		country_code=(doc.country_code or "").upper(),
		join_link=(doc.join_link or "").strip() or None,
		propose_event_link=(doc.propose_event_link or "").strip() or None,
		speak_link=(doc.speak_link or "").strip() or None,
		nav=menu(doc.menu_items),
		# {menu link: addresses that highlight it}, for site.js
		nav_highlight={r.link: [r.link, *lines(r.highlight_for)] for r in doc.menu_items},
		footer_links=[(r.label, r.link) for r in doc.footer_links],
		socials=[(r.label, r.url, r.icon) for r in doc.social_links],
		# The footer sign-up needs the Newsletter app, which sends the email that confirms it.
		newsletter_group=(doc.get("newsletter_group") or None) if "newsletter" in frappe.get_installed_apps() else None,
		announcement=announcement(doc),
		llms_summary=doc.llms_summary,
		robots_txt=doc.robots_txt,
		text={row.text_key: row.text for row in doc.shared_texts},
	)


PLACEHOLDERS = ("name", "short_name", "city", "country")


def fill(text, info=None, **values):
	"""Put the community's details, and any `values`, into text written with {community}, {city} etc."""
	if not text:
		return text
	info = info or details()
	text = text.replace("{community}", info.name or "")
	for key in PLACEHOLDERS:
		text = text.replace("{" + key + "}", info[key] or "")
	for key, value in values.items():
		text = text.replace("{" + key + "}", str(value) if value is not None else "")
	return text


def text(texts, key, where, **values):
	"""One piece of layout text from a Community Text table, with its placeholders filled in."""
	if key not in texts:
		frappe.throw(_("The website text '{0}' is missing from {1}. Run bench migrate to add it.").format(key, where))
	return fill(texts[key], **values)


def announcement(doc):
	"""The announcement bar's text, link and dates, or None when there is none or its last day has passed."""
	words = (doc.get("announcement_text") or "").strip()
	until, start = doc.get("announcement_until"), doc.get("announcement_from")
	today = frappe.utils.today()
	if not words or (until and str(until) < today) or (start and str(start) > today):
		return None
	return frappe._dict(
		text=words,
		link=(doc.get("announcement_link") or "").strip() or None,
		link_label=(doc.get("announcement_link_label") or "").strip() or None,
		start=str(start) if start else "",
		until=str(until) if until else "",
	)


# The colours and fonts the layout was designed with. build.py writes these into the pages and the
# stylesheet; Community Details > Design replaces them.
THEME_DEFAULTS = {
	"primary_color": "#0289F7",
	"accent_color": "#0289F7",
	"heading_color": "#171717",
	"text_color": "#171717",
	"border_color": "#D9EDFE",
	"tint_color": "#F2F9FF",
	"heading_font": "Poppins",
	"body_font": "Open Sans",
}
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def theme():
	"""{field: value} for the site's colours and fonts, falling back to the defaults for anything empty or invalid."""
	doc = frappe.get_cached_doc("Community Details")
	values = {}
	for field, default in THEME_DEFAULTS.items():
		value = (doc.get(field) or "").strip()
		if field.endswith("_color"):
			value = value.upper() if HEX.match(value) else default
		else:
			value = re.sub(r"[^\w \-]", "", value).strip() or default
		values[field] = value
	return values


# ---------------------------------------------------------------- images


@lru_cache(maxsize=256)
def _image_size(path, mtime):
	if path.lower().endswith(".svg"):
		with open(path, encoding="utf-8", errors="ignore") as f:
			head = f.read(4000)
		tag = re.search(r"<svg\b[^>]*>", head, re.S)
		tag = tag.group(0) if tag else ""
		w = re.search(r'\bwidth="([\d.]+)(?:px)?"', tag)
		h = re.search(r'\bheight="([\d.]+)(?:px)?"', tag)
		if w and h:
			return float(w.group(1)), float(h.group(1))
		box = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', tag)
		if box:
			return float(box.group(1)), float(box.group(2))
		raise ValueError("no size")
	from PIL import Image

	with Image.open(path) as image:
		return image.size


def local_path(src):
	"""The file on disk behind an image address in the app or the site's public files, or None."""
	path = None
	if src and src.startswith(APP_FILES):
		path = frappe.get_app_path(APP, "public", src.removeprefix(APP_FILES))
	elif src and src.startswith("/files/"):
		path = frappe.get_site_path("public", "files", src.removeprefix("/files/"))
	return path if path and os.path.exists(path) else None


def image_size(src):
	"""(width, height) of an image in the app or the site's files, or None when it cannot be read."""
	path = local_path(src)
	if not path:
		return None
	try:
		return _image_size(path, os.path.getmtime(path))
	except Exception:
		return None


def image_height(src, width=1600, default=600):
	"""The height an image has when shown `width` wide, read from the file so uploads need no sizes typed in."""
	size = image_size(src)
	if not size or not size[0]:
		return default
	return round(size[1] * width / size[0])


WEB_DIR = "web"


def web_image(src, width=1600):
	"""A WebP copy of an uploaded photo, at most `width` pixels wide, for showing on the site.
	Banners are often uploaded as PNGs of up to a megabyte; the copy is a small part of that.
	Made once per version of the file; anything that is not a PNG or JPG is shown as uploaded."""
	path = local_path(src)
	if not path or not src.lower().endswith((".png", ".jpg", ".jpeg")):
		return src
	stem = re.sub(r"[^\w-]+", "-", os.path.splitext(os.path.basename(path))[0]).strip("-").lower() or "image"
	size = image_size(src)
	if size:
		width = min(width, round(size[0]))  # never enlarged, so a narrow upload has one copy, not one per size asked
	version = hashlib.md5(f"{src}:{os.path.getmtime(path)}:{width}".encode()).hexdigest()[:8]
	name = f"{stem}-{version}.webp"
	folder = frappe.get_site_path("public", "files", WEB_DIR)
	target = os.path.join(folder, name)
	if not os.path.exists(target):
		try:
			from PIL import Image

			os.makedirs(folder, exist_ok=True)
			with Image.open(path) as image:
				image = image.convert("RGBA" if image.mode in ("RGBA", "LA", "P") else "RGB")
				image.thumbnail((width, width * 4))
				image.save(target, "WEBP", quality=82, method=6)
		except Exception:
			frappe.log_error(title=f"Web image for {src}")
			return src
		if os.path.getsize(target) >= os.path.getsize(path):
			os.remove(target)
			return src
	return f"/files/{WEB_DIR}/{name}"


SHARE_DIR = "share"


def share_image(src):
	"""The image link previews use. WhatsApp, LinkedIn and many email apps do not show WebP or AVIF,
	so those get a JPG copy, made once per version of the file, in the site's public files."""
	path = local_path(src)
	if not path or not src.lower().endswith((".webp", ".avif")):
		return src
	stem = os.path.splitext(os.path.basename(path))[0]
	version = hashlib.md5(f"{src}:{os.path.getmtime(path)}".encode()).hexdigest()[:8]
	name = f"{stem}-{version}.jpg"
	folder = frappe.get_site_path("public", "files", SHARE_DIR)
	target = os.path.join(folder, name)
	if not os.path.exists(target):
		try:
			from PIL import Image

			os.makedirs(folder, exist_ok=True)
			with Image.open(path) as image:
				image = image.convert("RGBA")
				flat = Image.new("RGB", image.size, "#ffffff")
				flat.paste(image, mask=image.split()[3])
				flat.thumbnail((1200, 1200))
				flat.save(target, "JPEG", quality=85, optimize=True, progressive=True)
		except Exception:
			frappe.log_error(title=f"Share image for {src}")
			return src
	return f"/files/{SHARE_DIR}/{name}"


VIDEO_LINKS = (
	(re.compile(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|embed/|shorts/|live/)|youtu\.be/)([\w-]{11})"), "https://www.youtube-nocookie.com/embed/{}"),
	(re.compile(r"vimeo\.com/(?:video/)?(\d+)"), "https://player.vimeo.com/video/{}"),
)


def video_embed(url):
	"""The embeddable address of a YouTube or Vimeo link, or None."""
	for pattern, embed in VIDEO_LINKS:
		if match := pattern.search(url or ""):
			return embed.format(match.group(1))
	return None


# ---------------------------------------------------------------- people and organisations


def _visible(doctype, fields, filters=None):
	return frappe.get_all(doctype, filters={"show_on_website": 1, **(filters or {})}, fields=fields, order_by="sort_order asc, creation asc")


# ---------------------------------------------------------------- Buzz: speakers, hosts and sponsors
#
# Events, speakers, hosts, venues and sponsors are Buzz records, entered once in Buzz. The website
# reads them here and shows the published events and the people and companies linked to them.


def social(rows):
	"""(linkedin, x) profile links from a Buzz Social Media Link table."""
	urls = [(r.url or "").strip() for r in rows or [] if (r.url or "").strip()]
	linkedin = next((u for u in urls if "linkedin.com" in u), None)
	x = next((u for u in urls if "x.com/" in u or "twitter.com/" in u), None)
	return linkedin, x


def speaker(name):
	"""A Buzz Speaker Profile in the shape the pages use, or None when it was deleted."""
	if not name or not frappe.db.exists("Speaker Profile", name):
		return None
	doc = frappe.get_cached_doc("Speaker Profile", name)
	linkedin, x = social(doc.get("social_media_links"))
	full_name = doc.display_name or frappe.db.get_value("User", doc.user, "full_name") or ""
	return frappe._dict(
		name=doc.name,
		full_name=full_name,
		role=doc.designation or "",
		company=doc.company or "",
		photo=doc.display_image or None,
		bio="",
		linkedin=linkedin,
		x_profile=x,
		who=", ".join(filter(None, [doc.designation, doc.company])),
		talk="",
	)


def host(name):
	"""A Buzz Event Host as an organisation, or None."""
	if not name or not frappe.db.exists("Event Host", name):
		return None
	doc = frappe.get_cached_doc("Event Host", name)
	links = [(r.url or "").strip() for r in doc.get("social_media_links") or [] if (r.url or "").strip()]
	return frappe._dict(
		name=doc.name,
		organisation_name=doc.name,
		logo=doc.logo or None,
		website=next((u for u in links if "linkedin.com" not in u), links[0] if links else None),
		description=doc.by_line or "",
		tier="",
	)


def sponsor(row):
	return frappe._dict(
		name=row.company_name,
		organisation_name=row.company_name,
		logo=row.company_logo or None,
		website=(row.website or "").strip() or None,
		description="",
		tier=frappe.db.get_value("Sponsorship Tier", row.tier, "title") if row.tier else "",
	)


def event_sponsors(event):
	rows = frappe.get_all("Event Sponsor", filters={"event": event}, fields=["company_name", "company_logo", "website", "tier"], order_by="creation asc")
	return [sponsor(r) for r in rows]


COMPANY_SUFFIXES = {"limited", "ltd", "inc", "llc", "plc", "llp", "company", "co", "group", "kenya"}


def org_key(name):
	"""A company name for matching the same company across records: "Navari Limited" is "navari"."""
	words = re.sub(r"[^a-z0-9 ]", " ", (name or "").lower()).split()
	while len(words) > 1 and words[-1] in COMPANY_SUFFIXES:
		words.pop()
	return " ".join(words)


def partners():
	"""The hosts and sponsors of the published events, each company once, newest events first. The
	community itself is left out."""
	info = details()
	seen, found = set(), []
	for event in events():
		if event.host and event.host != info.name:
			if org_key(event.host) not in seen and (org := host(event.host)):
				seen.add(org_key(event.host))
				found.append(org)
		for org in event_sponsors(event.name):
			key = org_key(org.organisation_name)
			if key not in seen:
				seen.add(key)
				found.append(org)
	return found


# ---------------------------------------------------------------- apps


def apps(community=False, featured=False):
	"""Community Apps shown on the website: the Frappe apps, or with `community` those the community
	built; with `featured` only those ticked for the home page."""
	filters = {"built_by_community": 1 if community else 0}
	if featured:
		filters["featured"] = 1
	rows = _visible("Community App", ["app_name", "category", "app_link", "summary", "built_by", "logo", "icon"], filters)
	for row in rows:
		row.logo = row.logo or None
		row.link = row.app_link or None
		row.external = bool(row.link and row.link.startswith("http"))
	return rows


def app_groups():
	"""[(category, apps)] of the Frappe apps in category order; apps without a category come last."""
	items = apps()
	order = frappe.get_all("Community App Category", order_by="sort_order asc, creation asc", pluck="name")
	groups = [(name, [a for a in items if a.category == name]) for name in order]
	groups.append((None, [a for a in items if a.category not in order]))
	return [(name, rows) for name, rows in groups if rows]


# ---------------------------------------------------------------- events


def zone_label(zone, moment):
	"""EAT, WAT, UTC…: the short name of a time zone at a moment, or its offset when it has none."""
	name = moment.replace(tzinfo=ZoneInfo(zone)).tzname() if zone else ""
	return name if name and not name.startswith(("+", "-")) else f"UTC{name}" if name else ""


def aware(moment, zone):
	return frappe.utils.get_datetime(moment).replace(tzinfo=ZoneInfo(zone or "Africa/Nairobi"))


def now():
	return datetime.now(ZoneInfo("UTC"))


def date_label(start, end):
	"""21 November 2026, or 21 – 22 November 2026 for an event over several days."""
	if start.date() == end.date():
		return frappe.utils.formatdate(start.date(), "d MMMM yyyy")
	if (start.year, start.month) == (end.year, end.month):
		return f"{start.day} – {frappe.utils.formatdate(end.date(), 'd MMMM yyyy')}"
	return f"{frappe.utils.formatdate(start.date(), 'd MMMM yyyy')} – {frappe.utils.formatdate(end.date(), 'd MMMM yyyy')}"


def clock(moment):
	return moment.strftime("%I:%M %p").lstrip("0")


EVENT_FIELDS = [
	"name", "title", "category", "medium", "host", "venue", "start_date", "start_time", "end_date", "end_time",
	"time_zone", "short_description", "about", "route", "banner_image", "card_image",
	"external_registration_page", "registration_url",
	"fk_featured", "fk_recording_link", "fk_slides_link", "fk_feedback_link",
]


def moment(day, time, zone):
	return aware(f"{day} {time or '00:00:00'}", zone)


def lede(text, limit=200):
	"""The opening of a text, for the top of an event's page: whole sentences up to `limit`
	characters, else cut at a word with an ellipsis."""
	text = re.sub(r"\s+", " ", text or "").strip()
	if len(text) <= limit:
		return text
	ends = [m.end() for m in re.finditer(r"[.!?](?=\s)", text[: limit + 1])]
	if ends and ends[-1] >= limit // 3:
		return text[: ends[-1]]
	return text[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def without_name(address, name):
	"""A venue's address without the venue's own name, which venues often repeat at its start."""
	parts = [part.strip() for part in (address or "").split(",")]
	return ", ".join(part for part in parts if part and part.lower() != (name or "").strip().lower())


def clean_html(html):
	"""An event's description without the empty paragraphs editors leave between real ones."""
	empty = r"<p[^>]*>(?:\s|&nbsp;|<br\s*/?>)*</p>"
	return re.sub(empty, "", html or "", flags=re.I).strip()


def event_card(r):
	"""A published Buzz Event in the shape the pages use."""
	zone = r.time_zone or "Africa/Nairobi"
	start = moment(r.start_date, r.start_time, zone)
	end = moment(r.end_date or r.start_date, r.end_time or r.start_time, zone)
	if end <= start:
		end = start + timedelta(hours=1)
	venue = frappe.db.get_value("Event Venue", r.venue, ["name", "address", "latitude", "longitude"], as_dict=True) if r.venue else None
	online = r.medium == "Online"
	map_link = None
	if venue and not online and (venue.latitude or venue.longitude):
		map_link = f"https://www.google.com/maps/search/?api=1&query={venue.latitude},{venue.longitude}"
	register = (r.registration_url or "").strip() if r.external_registration_page else f"/b/register/{r.route}"
	summary = (r.short_description or "").strip() or frappe.utils.strip_html(r.about or "").strip()[:220]
	return frappe._dict(
		name=str(r.name),
		title=r.title.strip(),
		kind=r.category or ("Webinar" if online else "Event"),
		route=f"{EVENT_HUB}/{r.route}",
		buzz_route=r.route,
		href=f"/{EVENT_HUB}/{r.route}",
		summary=summary,
		lede=lede(summary),
		banner=r.card_image or r.banner_image or None,
		banner_alt=r.title.strip(),
		start=start,
		end=end,
		zone=zone,
		date=date_label(start, end),
		time=f"{clock(start)} – {clock(end)} ({zone_label(zone, start)})",
		online=online,
		venue=(venue.name if venue else None) or ("Online" if online else ""),
		address=without_name(venue.address, venue.name) if venue else "",
		map_link=map_link,
		featured=bool(r.get("fk_featured")),
		host=r.host or None,
		upcoming=end > now(),
		links=frappe._dict(
			register=register or None,
			register_label=None,
			talk=None,
			feedback=(r.get("fk_feedback_link") or "").strip() or None,
			recording=(r.get("fk_recording_link") or "").strip() or None,
			slides=(r.get("fk_slides_link") or "").strip() or None,
		),
	)


def event_fields():
	"""EVENT_FIELDS that exist: the fk_ fields are custom fields this app adds to Buzz Event."""
	meta = frappe.get_meta("Buzz Event")
	return [f for f in EVENT_FIELDS if f == "name" or meta.has_field(f)]


def events():
	"""Every published Buzz Event with an address, newest first."""
	rows = frappe.get_all("Buzz Event", filters={"is_published": 1, "route": ["is", "set"]}, fields=event_fields(), order_by="start_date desc, start_time desc")
	return [event_card(r) for r in rows]


def upcoming_events():
	"""Events not yet over, soonest first."""
	return sorted((e for e in events() if e.upcoming), key=lambda e: e.start)


def past_events():
	"""Events that have ended, most recent first."""
	return [e for e in events() if not e.upcoming]


def spotlight():
	"""The event at the top of the home page: a featured upcoming one, else the next one, else None."""
	upcoming = upcoming_events()
	return next((e for e in upcoming if e.featured), upcoming[0] if upcoming else None)


def event_speakers(name):
	"""The event's featured speakers, then the speakers of its talks, each once with their talk."""
	people = {}
	for row in frappe.get_all("Event Featured Speaker", filters={"parent": name, "parenttype": "Buzz Event"}, fields=["speaker"], order_by="idx asc"):
		if (person := speaker(row.speaker)) and person.name not in people:
			people[person.name] = person
	for talk in frappe.get_all("Event Talk", filters={"event": name}, fields=["name", "title"], order_by="creation asc"):
		for row in frappe.get_all("Talk Speaker", filters={"parent": talk.name, "parenttype": "Event Talk"}, fields=["speaker"], order_by="idx asc"):
			person = people.get(row.speaker) or speaker(row.speaker)
			if person:
				person.talk = person.talk or talk.title or ""
				people[person.name] = person
	return list(people.values())


def stats():
	"""Numbers for the highlights strip: events held, and hosts and sponsors."""
	return frappe._dict(events=len(past_events()), partners=len(partners()))


def google_calendar_link(e):
	"""A link that adds the event to Google Calendar."""
	stamp = "%Y%m%dT%H%M%SZ"
	utc = ZoneInfo("UTC")
	where = e.venue if e.online else ", ".join(filter(None, [e.venue, e.address]))
	query = {
		"action": "TEMPLATE",
		"text": e.title,
		"dates": f"{e.start.astimezone(utc).strftime(stamp)}/{e.end.astimezone(utc).strftime(stamp)}",
		"details": f"{e.summary}\n\n{frappe.utils.get_url(e.href)}",
		"location": where,
	}
	return "https://calendar.google.com/calendar/render?" + urlencode(query)


def agenda(doc):
	"""The event's Buzz schedule as agenda rows: time, title, speaker and description."""
	rows = []
	for item in doc.get("schedule") or []:
		talk = frappe.db.get_value("Event Talk", item.talk, ["title", "description"], as_dict=True) if item.talk else None
		person = None
		if item.talk:
			first = frappe.get_all("Talk Speaker", filters={"parent": item.talk, "parenttype": "Event Talk"}, pluck="speaker", order_by="idx asc", limit=1)
			person = speaker(first[0]) if first else None
		times = " – ".join(clock(datetime.strptime(str(t), "%H:%M:%S")) for t in (item.start_time, item.end_time) if t)
		title = (talk.title if talk else "") or item.description or (item.type or "")
		rows.append(frappe._dict(time=times, title=title, speaker=person, description=item.description if talk else ""))
	return rows


def event_pages():
	"""{route: page} for each published Buzz Event, in the shape build.event_sections uses."""
	info = details()
	pages = {}
	every = events()
	for e in every:
		doc = frappe.get_doc("Buzz Event", e.name)
		others = [x for x in every if x.name != e.name]
		more = sorted([x for x in others if x.upcoming], key=lambda x: x.start) + [x for x in others if not x.upcoming]
		photos = [(r.image, r.alt or e.title, r.caption or "") for r in doc.get("fk_photos") or [] if r.image]
		pages[e.route] = dict(
			event=e,
			title=f"{e.title} | {info.short_name}",
			description=e.summary,
			h1=e.title,
			eyebrow=e.kind,
			about=clean_html(doc.about),
			host=host(doc.host),
			speakers=event_speakers(e.name),
			sponsors=event_sponsors(e.name),
			agenda=agenda(doc),
			photos=photos,
			video=video_embed(e.links.recording),
			calendar=google_calendar_link(e),
			more=more[:3],
			share_image=doc.meta_image or e.banner,
			modified=doc.modified,
		)
	return pages


def hidden_routes():
	"""{route: fallback} for Buzz Events that are not published: visitors go to the events page."""
	rows = frappe.get_all("Buzz Event", filters={"is_published": 0, "route": ["is", "set"]}, pluck="route")
	return {f"{EVENT_HUB}/{route}": f"/{EVENT_HUB}" for route in rows}


def on_buzz_change(doc, method=None, *args):
	"""doc_events hook: a Buzz record the website shows was saved, deleted or renamed."""
	if doc.doctype == "Buzz Event" and method == "on_update":
		before = doc.get_doc_before_save()
		if before and before.route and before.route != doc.route and doc.route:
			add_redirect(f"{EVENT_HUB}/{before.route}", f"/{EVENT_HUB}/{doc.route}")
	if doc.doctype == "Buzz Event" and method == "on_trash" and doc.route:
		add_redirect(f"{EVENT_HUB}/{doc.route}", f"/{EVENT_HUB}")
	queue_rebuild()


# ---------------------------------------------------------------- fixed pages


def site_pages():
	"""{route: page} for the Community Page records, in the shape build.py uses."""
	info = details()
	pages = {}
	for name in frappe.get_all("Community Page", pluck="name"):
		doc = frappe.get_doc("Community Page", name)
		filled = lambda value: fill(value, info)  # noqa: E731
		pages[doc.route] = dict(
			title=filled(doc.page_title),
			description=filled(doc.meta_description),
			eyebrow=doc.eyebrow or "",
			h1=filled(doc.heading),
			lead=filled(doc.lead),
			hero=(doc.hero_image, doc.hero_image_alt or "") if doc.hero_image else None,
			highlights=[(r.card_title, filled(r.description), r.icon or "zap") for r in doc.highlights],
			cards=[(r.card_title, filled(r.description), r.icon or "zap") for r in doc.cards],
			faqs=[(r.question, filled(r.answer)) for r in doc.faqs],
			sections=[r.section for r in doc.sections],
			text={row.text_key: row.text for row in doc.texts},
		)
	return pages
