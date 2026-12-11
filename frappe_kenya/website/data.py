"""Website content kept as records in the desk, so it changes without a code change.

The community's details (Community Details), the fixed pages (Community Page), events (Community
Event), speakers (Community Speaker) and sponsors and partners (Community Partner) are all records.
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


def queue_rebuild():
	# Install and migrate rebuild the site themselves once they finish (see hooks.py).
	if frappe.flags.in_install or frappe.flags.in_migrate or frappe.flags.in_patch or frappe.flags.in_test:
		return
	frappe.enqueue(
		"frappe_kenya.website.data.rebuild_job",
		queue="short",
		job_id=REBUILD_JOB,
		deduplicate=True,  # many saves in a row (say, a data import) still make one rebuild
		enqueue_after_commit=True,  # so the job sees the saved record
	)


def rebuild_job():
	from frappe_kenya.website import build

	build.run()
	frappe.db.commit()
	# A visitor's request that began before the commit can put the old page back in the page cache
	# after run() cleared it. Clear again once such requests are done.
	time.sleep(5)
	build.clear_caches()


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
		sponsor_link=(doc.sponsor_link or "").strip() or None,
		speak_link=(doc.speak_link or "").strip() or None,
		nav=menu(doc.menu_items),
		# {menu link: addresses that highlight it}, for site.js
		nav_highlight={r.link: [r.link, *lines(r.highlight_for)] for r in doc.menu_items},
		footer_links=[(r.label, r.link) for r in doc.footer_links],
		socials=[(r.label, r.url, r.icon) for r in doc.social_links],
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
	"primary_color": "#0270C9",
	"accent_color": "#0289F7",
	"heading_color": "#111827",
	"text_color": "#4B5563",
	"border_color": "#E3E8EF",
	"tint_color": "#F3F8FE",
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


def speaker(name):
	"""A Community Speaker as a dict, or None when it is hidden or was deleted."""
	row = frappe.db.get_value(
		"Community Speaker", {"name": name, "show_on_website": 1}, ["name", "full_name", "role", "company", "photo", "bio", "linkedin", "x_profile"], as_dict=True
	)
	if not row:
		return None
	row.photo = row.photo or None
	row.who = ", ".join(filter(None, [row.role, row.company]))
	return row


def speakers():
	"""Every speaker shown on the website, in Sort Order, with the events they spoke at (newest first)."""
	talks = {}
	for event in events():
		for s in event_speakers(event.name):
			talks.setdefault(s.name, []).append(event)
	people = []
	for row in _visible("Community Speaker", ["name"]):
		person = speaker(row.name)
		person.events = talks.get(row.name, [])
		people.append(person)
	return people


def partner(name):
	row = frappe.db.get_value("Community Partner", name, ["name", "organisation_name", "partner_type", "logo", "website", "description"], as_dict=True)
	if row:
		row.logo = row.logo or None
		row.website = row.website or None
	return row


def partners(partner_type=None):
	"""Organisations shown on the Partners page, in Sort Order; of one type with `partner_type`."""
	filters = {"partner_type": partner_type} if partner_type else {}
	return [partner(r.name) for r in _visible("Community Partner", ["name"], filters)]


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
	"name", "event_title", "event_type", "route", "summary", "banner_image", "banner_image_alt", "start", "end", "time_zone",
	"is_online", "venue", "address", "map_link", "featured", "host", "register_link", "register_label",
	"propose_talk_link", "sponsor_link", "feedback_link", "recording_link", "slides_link",
]


def event_card(r):
	start, end = aware(r.start, r.time_zone), aware(r.end, r.time_zone)
	return frappe._dict(
		name=r.name,
		title=r.event_title,
		kind=r.event_type,
		route=r.route,
		href=f"/{r.route}",
		summary=r.summary or "",
		banner=r.banner_image or None,
		banner_alt=r.banner_image_alt or r.event_title,
		start=start,
		end=end,
		zone=r.time_zone,
		date=date_label(start, end),
		time=f"{clock(start)} – {clock(end)} ({zone_label(r.time_zone, start)})",
		online=bool(r.is_online),
		venue=r.venue,
		address=r.address or "",
		map_link=(r.map_link or "").strip() or None,
		featured=bool(r.featured),
		host=r.host or None,
		upcoming=end > now(),
		links=frappe._dict(
			register=(r.register_link or "").strip() or None,
			register_label=(r.register_label or "").strip() or None,
			talk=(r.propose_talk_link or "").strip() or None,
			sponsor=(r.sponsor_link or "").strip() or None,
			feedback=(r.feedback_link or "").strip() or None,
			recording=(r.recording_link or "").strip() or None,
			slides=(r.slides_link or "").strip() or None,
		),
	)


def events():
	"""Every event shown on the website, newest first."""
	rows = frappe.get_all("Community Event", filters={"show_on_website": 1}, fields=EVENT_FIELDS, order_by="start desc")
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
	rows = frappe.get_all("Event Speaker", filters={"parent": name, "parenttype": "Community Event"}, fields=["speaker", "talk_title"], order_by="idx asc")
	people = []
	for row in rows:
		if person := speaker(row.speaker):
			person.talk = row.talk_title or ""
			people.append(person)
	return people


def stats():
	"""Numbers for the home page's highlights: events held, speakers and partners."""
	return frappe._dict(
		events=len(past_events()),
		speakers=frappe.db.count("Community Speaker", {"show_on_website": 1}),
		partners=frappe.db.count("Community Partner", {"show_on_website": 1}),
	)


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


def event_pages():
	"""{route: page} for each event shown on the website, in the shape build.event_sections uses."""
	info = details()
	pages = {}
	every = events()
	for e in every:
		doc = frappe.get_doc("Community Event", e.name)
		host = partner(doc.host) if doc.host else None
		sponsors = []
		for row in doc.sponsors:
			if org := partner(row.partner):
				org.tier = row.tier or ""
				sponsors.append(org)
		agenda = []
		for row in doc.agenda:
			person = speaker(row.speaker) if row.speaker else None
			agenda.append(frappe._dict(time=row.start_time or "", title=row.item_title, speaker=person, description=row.description or ""))
		others = [x for x in every if x.name != e.name]
		more = sorted([x for x in others if x.upcoming], key=lambda x: x.start) + [x for x in others if not x.upcoming]
		pages[e.route] = dict(
			event=e,
			title=doc.page_title or f"{e.title} | {info.short_name}",
			description=doc.meta_description or e.summary,
			h1=e.title,
			eyebrow=e.kind,
			about=doc.about or "",
			host=host,
			speakers=event_speakers(e.name),
			sponsors=sponsors,
			agenda=agenda,
			photos=[(r.image, r.alt, r.caption or "") for r in doc.photos],
			video=video_embed(e.links.recording),
			calendar=google_calendar_link(e),
			more=more[:3],
			share_image=e.banner,
			modified=doc.modified,
		)
	return pages


def hidden_routes():
	"""{route: fallback} for events unticked from the website: visitors go to the events page."""
	return {route: f"/{EVENT_HUB}" for route in frappe.get_all("Community Event", filters={"show_on_website": 0}, pluck="route") if route}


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
