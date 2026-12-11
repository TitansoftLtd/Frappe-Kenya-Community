"""Create or refresh the Frappe Kenya Community website as Builder pages.

Every page is generated from the desk records (see data.py); this file holds only the layout. It
runs on install, on every migrate, after any website record is saved, and hourly when an event has
moved from upcoming to past. Run it by hand with:

	bench --site <site> execute frappe_kenya.website.build.run

Re-running overwrites the generated pages, so change content in the desk records, not in Builder.
"""

import hashlib
import json
import os
import re

import frappe
from builder.ai.page_writer import expand_page_markup
from builder.builder.component_versions import pin_block, walk_blocks
from frappe.utils import escape_html
from frappe.utils.synchronization import filelock
from frappe.website.utils import clear_website_cache

from frappe_kenya.website import data as d
from frappe_kenya.website.styles import SITE_CSS, SITE_JS

# The colours the layout is drawn with; Community Details > Design swaps them (see themed()).
BLUE = "#0270C9"  # primary: buttons, links
SKY = "#0289F7"  # accent: labels, highlights
INK = "#111827"  # headings, dark bands
MUTED = "#4B5563"  # body text
LINE = "#E3E8EF"  # borders
TINT = "#F3F8FE"  # tinted backgrounds

SETS = f"""$wrap {{width:100%;max-width:1280px;margin:0 auto;padding:0 32px;box-sizing:border-box}} t{{padding:0 24px}} m{{padding:0 16px}}
$eyebrow {{font-size:13px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:{SKY}}}
$h2 {{font-family:Poppins;font-size:34px;font-weight:700;line-height:1.2;letter-spacing:-.01em;color:{INK}}} m{{font-size:26px}}
$h3 {{font-family:Poppins;font-size:19px;font-weight:600;line-height:1.35;color:{INK}}}
$lead {{font-size:18px;line-height:1.65;color:{MUTED}}} m{{font-size:16px}}
$body {{font-size:15.5px;line-height:1.7;color:{MUTED}}}
$btn {{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:14px 24px;border-radius:999px;background:{BLUE};color:#ffffff;font-weight:700;font-size:15.5px;text-decoration:none;white-space:nowrap}}
$btn2 {{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:13px 22px;border-radius:999px;border:1.5px solid {LINE};color:{INK};font-weight:700;font-size:15.5px;text-decoration:none;background:#ffffff;white-space:nowrap}}
$card {{display:flex;flex-direction:column;gap:8px;padding:26px;background:#ffffff;border:1px solid {LINE};border-radius:18px}} m{{padding:22px}}
$grid3 {{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px}} t{{grid-template-columns:repeat(2,minmax(0,1fr))}} m{{grid-template-columns:minmax(0,1fr);gap:16px}}
$grid4 {{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:20px}} t{{grid-template-columns:repeat(2,minmax(0,1fr))}} m{{grid-template-columns:minmax(0,1fr);gap:16px}}
$grid2 {{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px}} m{{grid-template-columns:minmax(0,1fr);gap:16px}}
$section {{display:flex;justify-content:center;width:100%;padding:72px 0}} t{{padding:56px 0}} m{{padding:44px 0}}
$stack {{display:flex;flex-direction:column;gap:16px}}
$navlink {{font-size:15px;font-weight:600;color:{INK};text-decoration:none;white-space:nowrap}}
"""


# ---------------------------------------------------------------- markup helpers


def q(value):
	"""A quoted markup value: an attribute, or text that is already HTML. The markup is one element
	a line, so line breaks (in HTML from a Text Editor field, say) become spaces, as a browser
	shows them anyway."""
	value = re.sub(r"\s*[\r\n]+\s*", " ", str(value))
	return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def t(value):
	"""Plain text from a record as quoted markup text: escaped, since block text is HTML."""
	return q(escape_html(str(value or "")))


def indent(lines, level):
	return [("  " * level) + line for line in lines]


def S(key, **values):
	"""Shared layout text from Community Details, with placeholders filled in."""
	return d.text(d.details().text, key, "Community Details (Shared Text)", **values)


def PS(p, key, **values):
	"""The page's own text for `key` when it has one, else the shared text."""
	if key in p.get("text", {}):
		return d.text(p["text"], key, f"the Community Page '{p['route']}'", **values)
	return S(key, **values)


def new_tab(href):
	"""Attributes that open links to other websites in a new tab."""
	return " target=_blank rel=noopener" if (href or "").startswith("http") else ""


def initials(name):
	return "".join(part[0] for part in (name or "?").split()[:2]).upper()


def button(label, href, primary=True, icon=None, extra=""):
	"""A button link. `icon` adds one of the site icons before the label."""
	kind = "$btn" if primary else "$btn2"
	cls = f".fk-bi.fk-i-{icon}" if icon else ""
	return f"a{cls} [href={q(href)}{new_tab(href)}] {t(label)} {kind}{extra}"


def dimensions(src):
	"""width and height attributes from the image file, so the browser keeps its space while it loads."""
	size = d.image_size(src)
	return f"width={round(size[0])} height={round(size[1])} " if size else ""


# ---------------------------------------------------------------- header and footer


def brand(size=40, footer=False):
	"""The logo, linking to the home page; with Show the Name ticked, the name beside it. The footer
	uses the logo for dark backgrounds. The logo keeps its own shape, `size` pixels high."""
	info = d.details()
	colour = "#ffffff" if footer else INK
	logo = info.logo_on_dark if footer else info.logo
	rows = [f"a.fk-brand [href=/ aria-label={q(info.name + ' home')}] {{display:flex;align-items:center;gap:12px;text-decoration:none;flex:none}}"]
	if logo:
		box = d.image_size(logo) or (1, 1)
		width = round(size * box[0] / box[1]) if box[1] else size
		small = round(width * 0.85), round(size * 0.85)
		rows.append(
			f"  img [src={q(logo)} alt={q(info.name)} width={width} height={size}] {{width:{width}px;height:{size}px;display:block}} m{{width:{small[0]}px;height:{small[1]}px}}"
		)
	if info.show_name or not logo:
		rows.append(f"  span {t(info.name)} {{font-family:Poppins;font-size:{17 if not footer else 18}px;font-weight:700;line-height:1.2;color:{colour};max-width:200px}} m{{font-size:15px;max-width:150px}}")
	return rows


def calendar_file(e):
	"""The address of an event's calendar file (seo.EventCalendarPage)."""
	return f"/calendar/{e.buzz_route}.ics"


def dropdown(link, children):
	"""A menu item with the items Shown Under it in a small panel that opens on hover. Phones have no
	hover, so there the items follow it in the menu row instead."""
	rows = [
		"div.fk-drop.fk-drop-small",
		"  " + link.replace("a [href=", "a.fk-drop-link [aria-haspopup=true href=", 1),
		"  div.fk-menu",
		"    div.fk-menu-inner",
		*[f"      a.fk-menu-link [href={q(href)}{new_tab(href)}] {t(label)}" for label, href in children],
	]
	rows += [f"a.fk-nav-sub [href={q(href)}{new_tab(href)}] {t(label)} $navlink" for label, href in children]
	return rows


def products_menu(link):
	"""The Products menu item with the panel that opens under it, as on Titan's site: what Frappe is
	on the left with two buttons, and app tiles on the right. Pointing at Explore Frappe products
	shows the Frappe apps ticked Feature on the Home Page; pointing at Explore Ecosystem Apps shows
	the apps built by the community (featured ones, else the first eight). Just the link while
	there are no apps or no Products page."""
	frappe_apps = d.apps(featured=True)
	eco = d.apps(community=True, featured=True) or d.apps(community=True)[:8]
	if not (frappe_apps or eco) or "products" not in d.site_pages():
		return [link]
	panes = [("frappe", S("menu_button"), "/products#apps", frappe_apps), ("eco", S("menu_eco_button"), "/products#community-apps", eco)]
	panes = [x for x in panes if x[3]]
	tabs = ["div.fk-mega-tabs"]
	grids = []
	for i, (key, label, href, items) in enumerate(panes):
		on = ".fk-on" if i == 0 else ""
		tabs.append(f"  a.fk-mega-btn.fk-mega-tab{on} [href={q(href)} data-fk-tab={key}] {t(label)}")
		grids.append(f"div.fk-mega-grid{'' if i == 0 else '.fk-off'} [data-fk-pane={key}]")
		for a in items:
			target = a.link or href
			grids += [f"  a.fk-mega-tile [href={q(target)}{new_tab(target)}]", f"    {app_logo(a, size=36)}", f"    span {t(a.app_name)}"]
	return [
		"div.fk-drop",
		"  " + link.replace("a [href=", "a.fk-drop-link [aria-haspopup=true href=", 1),
		"  div.fk-mega",
		"    div.fk-mega-inner",
		"      div.fk-mega-side",
		"        div.fk-mega-intro",
		f"          p {t(S('menu_eyebrow'))} {{font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#0289F7}}",
		f"          p.fk-mega-title {t(S('menu_title'))}",
		f"          p.fk-mega-text {t(S('menu_text'))}",
		*indent(tabs, 5),
		"        div.fk-mega-panes",
		*indent(grids, 5),
	]


def header_markup():
	info = d.details()
	nav = []
	for label, href, children in info.nav:
		link = f"a [href={q(href)}{new_tab(href)}] {t(label)} $navlink :hover{{color:{BLUE}}}"
		if href.rstrip("/") == "/products":
			nav += products_menu(link)
		elif children:
			nav += dropdown(link, children)
		else:
			nav.append(link)
	action = info.propose_event_link or f"/{d.EVENT_HUB}"
	return [
		SETS,
		f"header.fk-header {{display:flex;flex-direction:column;align-items:center;width:100%;background:#ffffff;border-bottom:1px solid {LINE};position:sticky;top:0;z-index:50}} // Header",
		"  div.fk-flag",
		"  div {display:flex;align-items:center;justify-content:space-between;gap:28px;width:100%;max-width:1280px;padding:12px 32px;box-sizing:border-box} m{flex-wrap:wrap;padding:10px 16px;gap:10px}",
		*indent(brand(46), 2),
		'    nav.fk-nav [aria-label="Main"] {display:flex;align-items:center;gap:28px} t{gap:20px} m{order:3;width:100%;gap:20px;overflow-x:auto;padding-bottom:4px}',
		*indent(nav, 3),
		f"    {button(S('header_button'), action, extra=' {padding:10px 18px;font-size:14.5px;flex:none}')}",
	]


def footer_markup():
	"""The footer: the brand with its social links, the site's links and how to reach the organisers,
	then the copyright line."""
	info = d.details()
	involve = [(S("footer_join"), info.join_link), (S("footer_speak"), info.speak_link)]
	involve = [(label, href) for label, href in involve if href]
	head = "{font-family:Poppins;font-size:15px;font-weight:700;letter-spacing:.04em;color:#ffffff}"
	link = "{font-size:15px;color:rgba(255,255,255,.72);text-decoration:none;line-height:1.5} :hover{color:#ffffff}"
	rows = [
		SETS,
		f"footer.fk-foot {{display:flex;justify-content:center;width:100%;padding:56px 0 28px;background:{INK}}} m{{padding:40px 0 24px}} // Footer",
		"  div $wrap $stack {gap:44px;position:relative;z-index:1} m{gap:36px}",
	]
	columns = [
		"div $stack {gap:18px}",
		*indent(brand(50, footer=True), 1),
		f"  p {t(info.footer_blurb)} {{font-size:15px;line-height:1.75;color:rgba(255,255,255,.68);max-width:400px}}",
		*(["  div.fk-socs {display:flex;gap:10px;flex-wrap:wrap;margin-top:4px}"] if info.socials else []),
		*[f"    a.fk-soc.fk-soc-{icon} [href={q(url)} target=_blank rel=noopener aria-label={q(label)} title={q(label)}]" for label, url, icon in info.socials],
	]
	if info.footer_links:
		columns += ["div $stack {gap:12px}", f"  p {t(S('footer_explore'))} {head}", *[f"  a.fk-flink [href={q(href)}{new_tab(href)}] {t(label)} {link}" for label, href in info.footer_links]]
	reach = [("mail", info.email, f"mailto:{info.email}" if info.email else None), ("phone", info.phone, f"tel:{info.phone}" if info.phone else None), ("pin", ", ".join(filter(None, [info.city, info.country])), None)]
	reach = [r for r in reach if r[1]]
	if reach or involve or info.propose_event_link:
		columns += ["div $stack {gap:12px}", f"  p {t(S('footer_contact'))} {head}"]
		for icon, value, href in reach:
			tag = f"a [href={q(href)}]" if href else "p"
			columns.append(f"  {tag}.fk-reach.fk-i-{icon} {t(value)} {link}")
		columns += [f"  a.fk-flink [href={q(href)}{new_tab(href)}] {t(label)} {link}" for label, href in involve]
		if info.propose_event_link:
			columns.append(f"  a.fk-foot-btn [href={q(info.propose_event_link)}{new_tab(info.propose_event_link)}] {t(S('footer_propose'))}")
	rows += newsletter_form(info)
	rows += [
		"    div.fk-foot-cols {display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr) minmax(0,1.3fr);gap:48px} t{grid-template-columns:repeat(2,minmax(0,1fr));gap:32px} m{grid-template-columns:minmax(0,1fr);gap:28px}",
		*indent(columns, 3),
		"    div {display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;padding-top:24px;border-top:1px solid rgba(255,255,255,.1)}",
		f"      p {t(S('copyright', year=frappe.utils.nowdate()[:4]))} {{font-size:14px;color:rgba(255,255,255,.55)}}",
		"      div {display:flex;align-items:center;gap:22px;flex-wrap:wrap}",
		f"        p {t(S('footer_note'))} {{font-size:14px;color:rgba(255,255,255,.55)}}",
		f"        a.fk-top [href={q('#')}] {t(S('back_to_top'))}",
	]
	return rows


def newsletter_form(info):
	"""The footer's sign-up: shown when Community Details names a Newsletter Email Group. site.js sends
	it to frappe_kenya.api.subscribe, which emails a link to confirm."""
	if not info.newsletter_group:
		return []
	messages = " ".join(f"data-{name}={q(S(key))}" for name, key in (("sending", "newsletter_sending"), ("thanks", "newsletter_thanks"), ("error", "newsletter_error")))
	return [
		"    div.fk-news-band {display:flex;align-items:center;justify-content:space-between;gap:20px 40px;flex-wrap:wrap;padding:26px 30px;border-radius:20px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.1)} m{padding:22px 20px}",
		"      div $stack {gap:6px;flex:1 1 320px}",
		f"        h2 {t(S('newsletter_title'))} {{font-family:Poppins;font-size:20px;font-weight:700;line-height:1.3;color:#ffffff}}",
		f"        p {t(S('newsletter_text'))} {{font-size:15px;line-height:1.6;color:rgba(255,255,255,.68)}}",
		f"      form.fk-news [{messages} novalidate] {{display:flex;flex-direction:column;gap:8px;flex:1 1 360px;max-width:480px}}",
		"        div.fk-news-row {display:flex;gap:10px} m{flex-direction:column}",
		f"          input.fk-news-input [type=email name=email required autocomplete=email placeholder={q(S('newsletter_placeholder'))} aria-label={q(S('newsletter_label'))}]",
		f"          button.fk-news-btn [type=submit] {t(S('newsletter_button'))}",
		"        p.fk-news-msg [role=status aria-live=polite]",
	]


def announcement_bar():
	"""The bar above the menu from Community Details > Design. site.js hides it outside its dates."""
	a = d.details().announcement
	if not a:
		return []
	return [
		f"  div.fk-announce [data-from={q(a.start)} data-until={q(a.until)} role=region aria-label={q(S('announcement_label'))}] {{display:flex;justify-content:center;flex-wrap:wrap;gap:4px 14px;padding:9px 16px;background:{INK};color:#ffffff;font-size:14px;line-height:1.45;text-align:center}}",
		f"    span {t(a.text)}",
		*([f"    a [href={q(a.link)}{new_tab(a.link)}] {t(a.link_label + ' →')} {{color:#ffffff;font-weight:700;text-decoration:underline;text-underline-offset:3px}}"] if a.link and a.link_label else []),
	]


def wrap_page(sections):
	return "\n".join(
		[
			SETS,
			f"div {{display:flex;flex-direction:column;width:100%;min-height:100vh;background:#ffffff;color:{INK};font-family:'Open Sans'}} // Page",
			*announcement_bar(),
			"  header use(fk-header)",
			"  main {display:flex;flex-direction:column;width:100%}",
			*indent(sections, 2),
			"  footer use(fk-footer)",
		]
	)


# ---------------------------------------------------------------- building blocks


def section_head(eyebrow, title, lead=None, level=2, center=False, link=None):
	"""A section's label, heading and text; `link` (label, href) adds a link on the right."""
	align = ";align-items:center;text-align:center;margin:0 auto" if center else ""
	head = [f"div $stack {{gap:12px{align};max-width:760px}}", f"  p {t(eyebrow)} $eyebrow", f"  h2 {t(title)} $h2"]
	if lead:
		head.append(f"  p {t(lead)} $lead")
	if not link:
		return indent(head, level)
	label, href = link
	return indent(
		[
			"div {display:flex;align-items:flex-end;justify-content:space-between;gap:16px 32px;flex-wrap:wrap}",
			*indent(head, 1),
			f"  a.fk-all [href={q(href)}] {t(label)}",
		],
		level,
	)


# The Community Page at this address is the site's not-found page: Builder serves a published page
# at /404 for every address that has no page.
NOT_FOUND = "404"


def plain_section(inner, tint=False, label=None, anchor=None):
	background = TINT if tint else "#ffffff"
	attrs = f" [id={anchor}]" if anchor else ""
	head = f"section.fk-reveal{attrs} $section {{background:{background};scroll-margin-top:90px}}" + (f" // {label}" if label else "")
	return [head, "  div $wrap $stack {gap:36px}", *inner]


def hero(p):
	"""The top of a fixed page: label, heading and text, centred, or beside the page's picture."""
	image = p.get("hero")
	rows = [
		f"section.fk-hero{'' if image else '.fk-hero-centre'} $section {{background:{TINT};padding:64px 0}} t{{padding:48px 0}} m{{padding:36px 0}} // Hero",
		"  div $wrap {display:flex;align-items:center;gap:56px;position:relative;z-index:1} t{flex-direction:column;align-items:flex-start;gap:36px}",
		"    div $stack {flex:1;gap:18px;align-items:center;text-align:center;max-width:860px;margin:0 auto}" if not image else "    div $stack {flex:1.1;gap:18px}",
		*([f"      p.fk-pill {t(p['eyebrow'])} $eyebrow"] if p.get("eyebrow") else []),
		*([f"      h1 {t(p['h1'])} {{font-family:Poppins;font-size:50px;letter-spacing:-.02em;font-weight:700;line-height:1.1;color:{INK}}} t{{font-size:40px}} m{{font-size:32px}}"] if p["h1"] else []),
		*[f"      p {t(text)} $lead" for text in d.paragraphs(p["lead"])],
	]
	if p["route"] == NOT_FOUND:
		rows += [
			"      div {display:flex;flex-wrap:wrap;gap:12px;justify-content:center;margin-top:6px}",
			f"        {button(PS(p, 'not_found_home'), '/', True)}",
			f"        {button(PS(p, 'not_found_events'), '/' + d.EVENT_HUB, False)}",
		]
	if image:
		src, alt = image
		rows += [
			"    div {flex:1;display:flex;justify-content:center} t{width:100%}",
			f"      img.fk-hero-img [src={q(src)} alt={q(alt)} {dimensions(src)}loading=eager fetchpriority=high] {{width:100%;max-width:620px;height:auto;border-radius:24px;display:block}}",
		]
	return rows


def date_badge(e):
	"""The day and month in a small badge on an event's banner."""
	return [
		"div.fk-date",
		f"  span {t(e.start.strftime('%d'))} {{font-family:Poppins;font-size:22px;font-weight:700;line-height:1;color:{INK}}}",
		f"  span {t(e.start.strftime('%b').upper())} {{font-size:11px;font-weight:700;letter-spacing:.1em;color:{BLUE}}}",
	]


def banner(e, cls="fk-banner", eager=False):
	"""An event's banner, or a branded panel with its type when it has none."""
	loading = "eager fetchpriority=high" if eager else "lazy"
	if e.banner:
		# The cover spans the page; cards are at most about 600px wide, so twice that covers sharp screens.
		src = d.web_image(e.banner, 1600 if eager else 1200)
		return [f"img.{cls} [src={q(src)} alt={q(e.banner_alt)} {dimensions(e.banner)}loading={loading}]"]
	return [f"div.{cls}.fk-banner-blank", f"  span {t(e.kind)}"]


def event_card(e):
	"""An event's card: banner with the date, type and place, title, when and where, and its summary."""
	place = S("online") if e.online else e.venue
	rows = [
		f"a.fk-event{'' if e.upcoming else '.fk-past'} [href={q(e.href)}] $card {{padding:0;gap:0;overflow:hidden;text-decoration:none}}",
		"  div.fk-event-media",
		*indent(banner(e), 2),
		*(indent(date_badge(e), 2) if not e.banner else []),
		"  div $stack {gap:10px;padding:22px 24px 24px;flex:1} m{padding:20px}",
		"    div {display:flex;flex-wrap:wrap;gap:8px}",
		f"      span.fk-chip {t(e.kind)}",
		f"      span.fk-chip.fk-chip-soft {t(place)}",
		*([f"      span.fk-chip.fk-chip-past {t(S('past_badge'))}"] if not e.upcoming else []),
		f"    h3 {t(e.title)} $h3 {{font-size:20px}}",
		f"    p.fk-meta.fk-i-calendar {t(e.date + ' · ' + e.time)}",
		f"    p.fk-clamp {t(e.summary)} $body {{font-size:15px}}",
		f"    p.fk-more {t(S('event_card_link'))}",
	]
	return rows


def event_grid(items, level=2):
	return indent(["div.fk-events $grid3", *indent([row for e in items for row in event_card(e)], 1)], level)


def no_events(p):
	"""What the upcoming events section says while nothing is scheduled."""
	info = d.details()
	links = [(S("propose_event"), info.propose_event_link, True), (S("join_button"), info.join_link, False)]
	return [
		f"    div.fk-empty.fk-empty-row {{display:flex;align-items:center;gap:22px;padding:26px 30px;border:1px solid {LINE};border-radius:20px;background:#ffffff}} t{{flex-direction:column;align-items:flex-start}}",
		"      span.fk-icon.fk-i-calendar {margin:0}",
		"      div $stack {flex:1;gap:4px}",
		f"        h3 {t(PS(p, 'upcoming_empty_title'))} $h3",
		f"        p {t(PS(p, 'upcoming_empty_text'))} $body",
		"      div {display:flex;flex-wrap:wrap;gap:12px;flex:none}",
		*[f"        {button(label, href, primary)}" for label, href, primary in links if href],
	]


def icon_cards(items, columns="$grid3", level=2, center=False):
	rows = [f"div {columns}"]
	card = "  div $card {gap:10px;align-items:center;text-align:center}" if center else "  div $card {gap:10px}"
	for title, text, icon in items:
		rows += [card, f"    span.fk-icon.fk-i-{icon}", f"    h3 {t(title)} $h3", f"    p {t(text)} $body"]
	return indent(rows, level)


def speaker_card(s):
	if s.photo:
		face = [
			"  div.fk-avatar",
			f"    img [src={q(s.photo)} alt={q(s.full_name)} width=132 height=132 loading=lazy] {{width:132px;height:132px;border-radius:50%;object-fit:cover;object-position:center top;display:block}}",
		]
	else:
		face = [f"  div.fk-avatar.fk-initials {t(initials(s.full_name))}"]
	rows = [
		"div.fk-speaker $card {align-items:center;text-align:center;gap:6px;padding:28px 20px 24px;box-sizing:border-box;width:calc(25% - 15px)} t{width:calc(50% - 10px)} m{width:100%}",
		*face,
		f"  h3 {t(s.full_name)} $h3 {{margin-top:10px;font-size:18px}}",
		*([f"  p {t(s.role)} {{font-size:14px;font-weight:600;color:{MUTED}}}"] if s.role else []),
		*([f"  p.fk-company {t(s.company)}"] if s.company else []),
		*([f"  p {t(s.talk)} {{font-size:14px;line-height:1.5;color:{INK};font-style:italic;margin-top:6px}}"] if s.get("talk") else []),
	]
	socials = [("linkedin", s.linkedin, "LinkedIn"), ("x", s.x_profile, "X")]
	socials = [x for x in socials if x[1]]
	if socials:
		rows.append("  div {display:flex;gap:8px;margin-top:8px}")
		rows += [f"    a.fk-soc.fk-soc-sm.fk-soc-{icon} [href={q(url)} target=_blank rel=noopener aria-label={q(s.full_name + ' on ' + label)}]" for icon, url, label in socials]
	return rows


def speaker_grid(people, level=2):
	# Rows that wrap and centre, so two or three speakers sit in the middle, not at the left.
	return indent(["div.fk-speakers {display:flex;flex-wrap:wrap;justify-content:center;gap:20px} m{gap:16px}", *indent([row for s in people for row in speaker_card(s)], 1)], level)


def logo_box(org, cls="fk-logo"):
	"""A partner's logo tile, linking to its website; its name when it has no logo."""
	tag = f"a.{cls}.fk-logo-link [href={q(org.website)} target=_blank rel=noopener title={q(org.organisation_name)}]" if org.website else f"div.{cls} [title={q(org.organisation_name)}]"
	inner = (
		f"  img [src={q(org.logo)} alt={q(org.organisation_name + ' logo')} loading=lazy width=180 height=72] {{max-width:100%;max-height:64px;object-fit:contain}}"
		if org.logo
		else f"  span {t(org.organisation_name)} {{font-family:Poppins;font-size:18px;font-weight:700;color:{INK};text-align:center}}"
	)
	return [tag, inner]


def logo_row(orgs, level=2, captions=False):
	rows = ["div.fk-logos {display:flex;flex-wrap:wrap;justify-content:center;gap:16px}"]
	for org in orgs:
		box = logo_box(org)
		rows += ["  " + box[0], "  " + box[1]]
		if captions and org.get("tier"):
			rows.append(f"    span.fk-tier {t(org.tier)}")
	return indent(rows, level)


def faq(items, level=2):
	rows = ["div.fk-faqs {display:flex;flex-direction:column;gap:12px;width:100%;max-width:900px}"]
	for question, answer in items:
		rows += [
			f"  div.fk-faq {{display:flex;flex-direction:column;background:#ffffff;border:1px solid {LINE};border-radius:16px}}",
			f"    h3 [role=button tabindex=0 aria-expanded=false] {t(question)} $h3 {{font-size:17px;padding:20px 24px;cursor:pointer}} m{{font-size:16px;padding:18px 20px}}",
			"    div.fk-faq-a",
			"      div {min-height:0;overflow:hidden}",
			f"        p {t(answer)} $body {{padding:0 24px 22px}} m{{padding:0 20px 18px}}",
		]
	return indent(rows, level)


def cta(p=None):
	"""The dark band at the end of a page: propose an event, join the community."""
	info = d.details()
	p = p or {"text": {}, "route": ""}
	links = [(S("propose_event"), info.propose_event_link, True), (S("join_button"), info.join_link, False)]
	links = [x for x in links if x[1]]
	return [
		f"section.fk-cta $section {{background:{INK};padding:80px 0}} m{{padding:52px 0}} // Call to action",
		"  div $wrap {position:relative;z-index:1;display:flex;align-items:center;justify-content:space-between;gap:36px} t{flex-direction:column;align-items:flex-start}",
		"    div $stack {gap:12px;flex:1;max-width:720px}",
		f"      p {t(PS(p, 'cta_eyebrow'))} $eyebrow {{color:#0289F7}}",
		f"      h2 {t(PS(p, 'cta_title'))} $h2 {{color:#ffffff}}",
		f"      p {t(PS(p, 'cta_text'))} $lead {{color:rgba(255,255,255,.8)}}",
		"    div {display:flex;flex-wrap:wrap;gap:12px;flex:none}",
		*[
			f"      {button(label, href, primary=True, extra=' {background:#ffffff;color:' + INK + '}') if index == 0 else button(label, href, primary=False, extra=' {background:transparent;color:#ffffff;border-color:rgba(255,255,255,.35)}')}"
			for index, (label, href, _primary) in enumerate(links)
		],
	]


# ---------------------------------------------------------------- page sections


def highlights_section(p, tint):
	"""A strip of numbers (events held, partners) and the page's highlight points."""
	numbers = d.stats()
	items = [(str(numbers.events), S("stat_events")), (str(numbers.partners), S("stat_partners"))]
	rows = [
		f"section $section {{background:#ffffff;padding:36px 0;border-bottom:1px solid {LINE}}} m{{padding:28px 0}} // Highlights",
		f"  div $wrap {{display:grid;grid-template-columns:repeat({len(items)},minmax(0,1fr)) minmax(0,2fr);gap:28px;align-items:center}} t{{grid-template-columns:repeat({len(items)},minmax(0,1fr))}} m{{grid-template-columns:repeat({len(items)},minmax(0,1fr));gap:12px}}",
	]
	for value, label in items:
		rows += [
			"    div $stack {gap:2px}",
			f"      p.fk-stat {t(value)}",
			f"      p {t(label)} {{font-size:14px;font-weight:600;color:{MUTED}}}",
		]
	if p.get("highlights"):
		rows.append("    div {display:flex;flex-direction:column;gap:14px} t{grid-column:1 / -1}")
		for title, text, icon in p["highlights"]:
			rows += [
				"      div {display:flex;gap:14px;align-items:flex-start}",
				f"        span.fk-icon.fk-icon-sm.fk-i-{icon}",
				"        div $stack {gap:2px}",
				f"          p {t(title)} {{font-family:Poppins;font-size:15.5px;font-weight:600;color:{INK}}}",
				f"          p {t(text)} {{font-size:14px;line-height:1.55;color:{MUTED}}}",
			]
	return rows


# Pages that skip the upcoming events section while nothing is scheduled, so it does not open on an
# empty banner; the events page keeps it, to say when the next one is coming.
SHORT_PAGES = {"home", NOT_FOUND}


def upcoming_section(p, tint):
	items = d.upcoming_events()
	if not items and p["route"] in SHORT_PAGES:
		return []
	body = event_grid(items) if items else no_events(p)
	return plain_section([*section_head(PS(p, "upcoming_eyebrow"), PS(p, "upcoming_title"), PS(p, "upcoming_lead")), *body], tint=tint, label="Upcoming events", anchor="upcoming")


def past_section(p, tint):
	items = d.past_events()
	if not items:
		return []
	home = p["route"] in SHORT_PAGES
	link = (S("all_events"), f"/{d.EVENT_HUB}#past") if home and len(items) > 3 else None
	items = items[:3] if home else items
	return plain_section([*section_head(PS(p, "past_eyebrow"), PS(p, "past_title"), PS(p, "past_lead"), link=link), *event_grid(items)], tint=tint, label="Past events", anchor="past")


def why_join_section(p, tint):
	if not p.get("cards"):
		return []
	return plain_section([*section_head(PS(p, "why_eyebrow"), PS(p, "why_title"), PS(p, "why_lead"), center=True), *icon_cards(p["cards"], center=True)], tint=tint, label="Why join")


def about_section(p, tint):
	"""An about or custom page's cards, two or three a row."""
	if not p.get("cards"):
		return []
	columns = "$grid2" if len(p["cards"]) in (2, 4) else "$grid3"
	return plain_section([*section_head(PS(p, "about_eyebrow"), PS(p, "about_title"), center=True), *icon_cards(p["cards"], columns, center=True)], tint=tint, label="About")


# The hosts and sponsors of the published Buzz events, each company once.
def partners_section(p, tint):
	"""Every host and sponsor of the published events, each once, as one group of partners."""
	orgs = d.partners()
	if not orgs:
		return []
	rows = [*section_head(PS(p, "partners_eyebrow"), PS(p, "partners_title"), PS(p, "partners_lead"), center=True), *logo_row(orgs)]
	described = [o for o in orgs if o.description] if p["route"] == "partners" else []
	if described:
		rows.append("    div $grid3")
		for o in described:
			rows += ["      div $card {gap:8px}", f"        h3 {t(o.organisation_name)} $h3 {{font-size:17px}}", f"        p {t(o.description)} $body {{font-size:15px}}"]
	return plain_section(rows, tint=tint, label="Partners")


def faq_section(p, tint):
	if not p.get("faqs"):
		return []
	return plain_section([*section_head(PS(p, "faq_eyebrow"), PS(p, "faq_title"), center=True), "    div {display:flex;justify-content:center;width:100%}", *faq(p["faqs"], level=3)], tint=tint, label="FAQ")


# ---------------------------------------------------------------- Frappe apps


def app_logo(a, size=48):
	"""An app's logo, or its icon in a blue tile when it has none."""
	if a.logo:
		return f"img [src={q(a.logo)} alt={q(a.app_name + ' logo')} width={size} height={size} loading=lazy] {{width:{size}px;height:{size}px;object-fit:contain;display:block;flex:none}}"
	return f"span.fk-icon.fk-app-ico.fk-i-{a.icon or 'layers'}"


def app_card(a, more=True, compact=False):
	"""An app's card: logo, name, what it does and, when it has a link, where it leads. A compact card
	is smaller, keeps its summary to two lines and carries its category for the filters."""
	attrs = f" data-fk-cat={q(a.category or '')}" if compact else ""
	tag = f"a.fk-app [href={q(a.link)}{new_tab(a.link)}{attrs}]" if a.link else f"div.fk-app{' [' + attrs.strip() + ']' if attrs else ''}"
	rows = [
		f"{tag} $card {{gap:{8 if compact else 10}px;padding:{20 if compact else 24}px;text-decoration:none}}",
		f"  {app_logo(a, 40 if compact else 48)}",
		f"  h3 {t(a.app_name)} $h3 {{font-size:{17 if compact else 18}px;margin-top:{4 if compact else 6}px}}",
	]
	if a.get("built_by"):
		rows.append(f"  p {t(S('app_built_by', maker=a.built_by))} {{font-size:13.5px;font-weight:600;color:{SKY}}}")
	if a.summary and compact:
		rows.append(f"  p.fk-clamp {t(a.summary)} $body {{font-size:14.5px;line-height:1.55}}")
	elif a.summary:
		rows.append(f"  p {t(a.summary)} $body {{font-size:15px;line-height:1.6}}")
	if a.link and more:
		rows.append(f"  p.fk-app-more {t(S('app_link_external') if a.external else S('app_link'))} {{font-size:14.5px;font-weight:700;color:{BLUE};margin-top:auto;padding-top:4px}}")
	return rows


def app_grid(items, level=2):
	return indent(["div $grid4 {gap:18px}", *indent([row for a in items for row in app_card(a)], 1)], level)


def discover_section(p, tint):
	"""What Frappe is, with the apps ticked for the home page and a link to the Products page."""
	items = d.apps(featured=True)
	rows = [*section_head(PS(p, "discover_eyebrow"), PS(p, "discover_title"), PS(p, "discover_lead"), center=True)]
	if items:
		rows += app_grid(items)
	if "products" in d.site_pages() and p["route"] != "products":
		rows.append(f"    {button(S('discover_button'), '/products', extra=' {align-self:center}')}")
	section = plain_section(rows, tint=tint, label="Discover Frappe", anchor="frappe")
	section[0] = section[0].replace("section.fk-reveal", "section.fk-reveal.fk-dark", 1)
	return section


def frappe_apps_section(p, tint):
	"""The Frappe apps by category, as on Titan's products page."""
	groups = d.app_groups()
	if not groups:
		return []
	rows = [*section_head(PS(p, "apps_eyebrow"), PS(p, "apps_title"), PS(p, "apps_lead"))]
	for category, items in groups:
		block = ["div $stack {gap:16px}"]
		if category:
			block.append(f"  h3.fk-app-group {t(category)}")
		rows += indent(block, 2) + app_grid(items, 3)
	return plain_section(rows, tint=tint, label="Frappe apps", anchor="apps")


def community_apps_section(p, tint):
	"""Apps the community built on Frappe; while there are none, an invitation to share one."""
	items = d.apps(community=True)
	rows = [*section_head(PS(p, "community_apps_eyebrow"), PS(p, "community_apps_title"), PS(p, "community_apps_lead"))]
	share = d.details().propose_event_link
	if items:
		groups = {}
		for a in items:
			groups.setdefault(a.category or "", []).append(a)
		for category, apps in groups.items():
			if len(groups) > 1 and category:
				rows.append(f"    h3.fk-app-group {t(category)}")
			rows += app_grid(apps)
		rows += [
			"    div {display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:12px 20px;text-align:center}",
			f"      p {t(PS(p, 'community_apps_more'))} $body",
			*([f"      {button(S('community_apps_button'), share, primary=False)}"] if share else []),
		]
	else:
		rows += [
			f"    div.fk-empty $stack {{gap:12px;align-items:center;text-align:center;padding:40px 28px;border:1.5px dashed {LINE};border-radius:20px;background:#ffffff}}",
			"      span.fk-icon.fk-i-code",
			f"      h3 {t(PS(p, 'community_apps_empty_title'))} $h3",
			f"      p {t(PS(p, 'community_apps_empty_text'))} $body {{max-width:560px}}",
			*([f"      {button(S('community_apps_button'), share)}"] if share else []),
		]
	return plain_section(rows, tint=tint, label="Community apps", anchor="community-apps")


def app_pane(key, lead, groups, label, active, tail=()):
	"""One tab of the apps section: its text, a filter per category when there are several, and the
	apps as compact cards."""
	items = [a for _category, apps in groups for a in apps]
	rows = [f"div.fk-tabpane{'' if active else '.fk-off'} [id={key}-pane role=tabpanel data-fk-pane={key} aria-label={q(label)}] $stack {{gap:22px}}"]
	if lead:
		rows.append(f"  p {t(lead)} $lead {{max-width:820px}}")
	named = [category for category, _apps in groups if category]
	if len(named) > 1:
		rows.append(f"  div.fk-filters [role=group aria-label={q(S('apps_filter_label'))}]")
		rows.append(f"    button.fk-filter.fk-on [type=button data-fk-filter=* aria-pressed=true] {t(S('apps_filter_all'))}")
		rows += [f"    button.fk-filter [type=button data-fk-filter={q(category)} aria-pressed=false] {t(category)}" for category in named]
	rows += ["  div $grid4 {gap:16px}", *indent([row for a in items for row in app_card(a, compact=True)], 2)]
	return [*rows, *tail]


def apps_tabs_section(p, tint):
	"""The Frappe apps and the community's custom solutions as two tabs, each with category filters.
	/products#apps opens the first tab and /products#community-apps the second."""
	frappe_groups = d.app_groups()
	community = d.apps(community=True)
	community_groups = {}
	for a in community:
		community_groups.setdefault(a.category or "", []).append(a)
	community_groups = list(community_groups.items())
	share = d.details().propose_event_link
	tail = [
		"  div {display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:12px 20px;text-align:center;margin-top:8px}",
		f"    p {t(PS(p, 'community_apps_more'))} $body",
		*([f"    {button(S('community_apps_button'), share, primary=False)}"] if share else []),
	]
	panes = [
		("apps", S("apps_tab"), PS(p, "apps_lead"), frappe_groups, len(d.apps()), ()),
		("community-apps", S("community_apps_tab"), PS(p, "community_apps_lead"), community_groups, len(community), tail),
	]
	panes = [pane for pane in panes if pane[4]]
	if not panes:
		return []
	rows = [*section_head(PS(p, "apps_tabs_eyebrow"), PS(p, "apps_tabs_title"))]
	if len(panes) > 1:
		rows.append(f"    div.fk-tabs [role=tablist aria-label={q(S('apps_tabs_title'))}]")
		for index, (key, label, _lead, _groups, count, _tail) in enumerate(panes):
			on = index == 0
			rows += [
				f"      button.fk-tab{'.fk-on' if on else ''} [type=button role=tab id={key}-tab data-fk-tab={key} aria-controls={key}-pane aria-selected={'true' if on else 'false'}]",
				f"        span {t(label)}",
				f"        span.fk-tab-count {t(str(count))}",
			]
	for index, (key, label, lead, groups, _count, extra) in enumerate(panes):
		rows += indent(app_pane(key, lead, groups, label, index == 0, extra), 2)
	return plain_section(rows, tint=tint, label="Apps", anchor="products")


# Sections, by the name chosen in a page's Page Sections table. Each takes the page and whether its
# background is tinted. Banded sections have a background of their own, so white and tinted keep
# alternating around them.
SECTIONS = {
	"Highlights": highlights_section,
	"Upcoming events": upcoming_section,
	"Past events": past_section,
	"Why join": why_join_section,
	"Discover Frappe": discover_section,
	"Frappe apps": frappe_apps_section,
	"Community apps": community_apps_section,
	"Apps in tabs": apps_tabs_section,
	"About": about_section,
	"Partners": partners_section,
	"FAQ": faq_section,
	"Call to action": lambda p, tint: cta(p),
}
BANDED = {"Highlights", "Discover Frappe", "Call to action"}
# Each kind's usual sections, used while its Page Sections table is empty.
DEFAULT_SECTIONS = {
	"home": ["Upcoming events", "Past events", "Why join", "Discover Frappe", "Partners", "Call to action"],
	"products": ["Apps in tabs", "About", "Call to action"],
	"events": ["Upcoming events", "Past events", "Call to action"],
	"partners": ["Partners", "Call to action"],
	"about": ["About", "Discover Frappe", "Why join", "Call to action"],
	"custom": ["About", "FAQ", "Call to action"],
}


def page_kind(route):
	return route if route in DEFAULT_SECTIONS and route != "custom" else "custom"


def allowed_sections(kind):
	"""Every section any page can list (they all work anywhere; each page kind has its usual set)."""
	return list(SECTIONS)


def chosen_sections(route, page):
	return page.get("sections") or DEFAULT_SECTIONS[page_kind(route)]


ROTATION_ROWS = 4


def app_rotation(apps, level=2):
	"""Rows of app tiles sliding past, each row the other way. Each row holds its apps twice, so the
	slide loops without a gap; the second copy is hidden from screen readers and the keyboard."""
	rows = ["div.fk-rot-wrap {display:flex;flex-direction:column;gap:22px;min-width:0}", "  div.fk-rot"]
	for index in range(ROTATION_ROWS):
		chunk = apps[index::ROTATION_ROWS]
		if not chunk:
			continue
		rows += [f"    div.fk-rot-row{'.fk-rot-rev' if index % 2 else ''}", "      div.fk-rot-track"]
		for copy in (False, True):
			for a in chunk:
				hidden = " aria-hidden=true tabindex=-1" if copy else ""
				tag = f"a.fk-rot-tile [href={q(a.link)}{new_tab(a.link)}{hidden}]" if a.link else f"div.fk-rot-tile{' [aria-hidden=true]' if copy else ''}"
				rows += [f"        {tag}", f"          {app_logo(a, 44)}", f"          span {t(a.app_name)}"]
	return indent(rows, level)


def home_hero(p):
	"""The home page's top: the Frappe apps sliding past on the left, with the next or latest event,
	and the community's pitch on the right. Without enough apps: the next event, or the page's photo."""
	info = d.details()
	e = d.spotlight()
	# The second button joins the community when there is a link for it, else opens the Products page.
	products = "/products" if "products" in d.site_pages() else None
	second = (S("join_button"), info.join_link, False) if info.join_link else (S("hero_products_button"), products, False)
	buttons = [(S("hero_events_button"), f"/{d.EVENT_HUB}", True), second]
	rows = [
		f"section.fk-hero $section {{background:{TINT};padding:72px 0}} t{{padding:52px 0}} m{{padding:36px 0}} // Hero",
		"  div $wrap {display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:56px;align-items:center;position:relative;z-index:1} t{grid-template-columns:minmax(0,1fr);gap:40px}",
		# Without a heading, the label is the page's heading and the text is centred under it.
		*(
			[
				"    div.fk-hero-text $stack {gap:20px}",
				*([f"      p.fk-pill {t(p['eyebrow'])} $eyebrow"] if p.get("eyebrow") else []),
				f"      h1 {t(p['h1'])} {{font-family:Poppins;font-size:56px;letter-spacing:-.02em;font-weight:700;line-height:1.08;color:{INK}}} t{{font-size:44px}} m{{font-size:34px}}",
			]
			if p["h1"]
			else [
				"    div.fk-hero-text.fk-hero-text-centre $stack {gap:22px;align-items:center;text-align:center}",
				f"      h1.fk-pill {t(p.get('eyebrow') or info.name)} $eyebrow {{font-size:15px;padding:9px 18px 9px 14px}}",
			]
		),
		*[f"      p {t(text)} $lead" for text in d.paragraphs(p["lead"])],
		"      div {display:flex;flex-wrap:wrap;gap:12px;margin-top:6px" + ("" if p["h1"] else ";justify-content:center") + "}",
		*[f"        {button(label, href, primary)}" for label, href, primary in buttons if href],
	]
	apps = [a for a in d.apps() + d.apps(community=True)]
	if len(apps) >= 8:
		# The apps go first, so they sit on the left; the text column keeps its place on small screens.
		rows[1] = rows[1].replace("minmax(0,1.1fr) minmax(0,1fr)", "minmax(0,1fr) minmax(0,1.05fr)")
		rows[2:2] = app_rotation(apps)
	elif e:
		register = e.links.register
		rows += [
			"    a.fk-spot [href=" + q(e.href) + "] {display:flex;flex-direction:column;background:#ffffff;border-radius:24px;overflow:hidden;text-decoration:none}",
			"      div.fk-event-media",
			*indent(banner(e, eager=True), 4),
			f"        span.fk-spot-badge {t(S('spotlight_badge'))}",
			"      div $stack {gap:10px;padding:24px 26px 26px} m{padding:20px}",
			"        div {display:flex;flex-wrap:wrap;gap:8px}",
			f"          span.fk-chip {t(e.kind)}",
			f"          span.fk-chip.fk-chip-soft {t(S('online') if e.online else e.venue)}",
			f"        h2 {t(e.title)} $h3 {{font-size:24px}} m{{font-size:21px}}",
			f"        p.fk-meta.fk-i-calendar {t(e.date + ' · ' + e.time)}",
			*([f"        p.fk-meta.fk-i-pin {t(', '.join(filter(None, [e.venue, e.address])))}"] if not e.online else []),
			f"        p.fk-more {t(S('spotlight_link') if not register else (e.links.register_label or S('register')) + ' →')}",
		]
	elif p.get("hero"):
		src, alt = p["hero"]
		latest = next(iter(d.past_events()), None)
		rows += [
			"    div.fk-hero-frame {position:relative;display:flex;justify-content:center}",
			f"      img.fk-hero-img [src={q(src)} alt={q(alt)} {dimensions(src)}loading=eager fetchpriority=high] {{width:100%;height:auto;border-radius:24px;display:block}}",
		]
		if latest:
			rows += [
				f"      a.fk-float [href={q(latest.href)}]",
				f"        span.fk-float-label {t(S('latest_event_badge'))}",
				f"        span.fk-float-title {t(latest.title)}",
				f"        span.fk-float-date {t(latest.date)}",
			]
	return rows


def layout(route, p):
	"""The top of the page, then its sections in order. White and tinted backgrounds alternate."""
	rows = home_hero(p) if route == "home" else hero(p)
	light = 0
	for name in chosen_sections(route, p):
		if name not in SECTIONS:
			continue  # a section this version no longer has; the desk refuses new ones
		part = SECTIONS[name](p, light % 2 == 1)
		if part and name not in BANDED:
			light += 1
		rows += part
	return rows


# ---------------------------------------------------------------- an event's page


def event_actions(p):
	"""The event's buttons: register and take part while it is coming up; recording, slides and
	feedback once it has ended. Each shows only when its link is filled in."""
	e = p["event"]
	links = e.links
	if e.upcoming:
		items = [
			(links.register_label or S("register"), links.register, True, "ticket"),
			(S("propose_talk"), links.talk, False, "mic"),
		]
	else:
		items = [
			(S("watch_recording"), links.recording if not p["video"] else "#recording", True, "play"),
			(S("view_slides"), links.slides, False, "file"),
			(S("give_feedback"), links.feedback, False, "message"),
		]
	return [button(label, href, primary, icon) for label, href, primary, icon in items if href]


def event_facts(e):
	"""When and where, as three tiles in a strip."""
	place = S("online") if e.online else ", ".join(filter(None, [e.venue, e.address]))
	facts = [("calendar", S("details_when"), e.date), ("clock", S("details_time"), e.time), ("video" if e.online else "pin", S("details_where"), place)]
	rows = ["div.fk-facts {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));border-radius:18px;background:#ffffff} m{grid-template-columns:minmax(0,1fr)}"]
	for icon, label, value in facts:
		rows += [
			"  div.fk-fact {display:flex;gap:12px;align-items:flex-start;padding:16px 18px;min-width:0}",
			f"    span.fk-icon.fk-icon-sm.fk-i-{icon}",
			"    div $stack {gap:2px;min-width:0}",
			f"      p {t(label)} {{font-size:11.5px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:{SKY}}}",
			f"      p {t(value)} {{font-size:14.5px;line-height:1.45;font-weight:600;color:{INK}}}",
		]
	return rows


def event_hero(p):
	"""The top of an event's page: its type and status, title, a sentence or two about it, when and
	where, its buttons, and its banner."""
	e = p["event"]
	actions = event_actions(p)
	status = S("upcoming_badge") if e.upcoming else S("past_badge")
	rows = [
		f"section.fk-hero $section {{background:{TINT};padding:44px 0 64px}} t{{padding:36px 0 48px}} m{{padding:28px 0 36px}} // Hero",
		"  div $wrap $stack {gap:30px;position:relative;z-index:1}",
		"    nav.fk-crumbs [aria-label=Breadcrumb] {display:flex;flex-wrap:wrap;gap:8px;font-size:14px;color:" + MUTED + "}",
		f"      a [href=/{d.EVENT_HUB}] {t(S('breadcrumb_events'))} {{color:{BLUE};font-weight:600;text-decoration:none}} :hover{{text-decoration:underline}}",
		"      span \"/\"",
		f"      span {t(e.title)}",
		"    div {display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.1fr);gap:52px;align-items:center} t{grid-template-columns:minmax(0,1fr);gap:32px}",
		"      div $stack {gap:20px}",
		"        div {display:flex;flex-wrap:wrap;gap:8px}",
		f"          span.fk-chip {t(e.kind)}",
		f"          span.fk-chip{'.fk-chip-live' if e.upcoming else '.fk-chip-past'} {t(status)}",
		f"        h1 {t(e.title)} {{font-family:Poppins;font-size:48px;letter-spacing:-.02em;font-weight:700;line-height:1.1;color:{INK}}} t{{font-size:40px}} m{{font-size:31px}}",
		*([f"        p {t(e.lede)} $lead"] if e.lede else []),
		*(["        div {display:flex;flex-wrap:wrap;gap:12px;margin-top:4px}", *[f"          {a}" for a in actions]] if actions else []),
		"      div.fk-event-cover",
		*indent(banner(e, cls="fk-cover", eager=True), 4),
		*indent(event_facts(e), 2),
	]
	return rows


def detail_row(icon, label, value_rows, logo=None):
	"""One line of the details card: an icon tile (or a logo in its place), a label and the value."""
	tile = (
		f"    img.fk-detail-logo [src={q(logo[0])} alt={q(logo[1])} width=38 height=38 loading=lazy] {{width:38px;height:38px;flex:none;object-fit:contain;border-radius:11px;background:#ffffff;border:1px solid {LINE};box-sizing:border-box;padding:3px}}"
		if logo
		else f"    span.fk-icon.fk-icon-sm.fk-i-{icon}"
	)
	return [
		"  div {display:flex;gap:14px;align-items:flex-start}",
		tile,
		"    div $stack {gap:3px;min-width:0}",
		f"      p {t(label)} {{font-size:12px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:{SKY}}}",
		*indent(value_rows, 3),
	]


def event_details_card(p):
	"""The card beside the event's description: when, where, who hosts it, and calendar links."""
	e = p["event"]
	info = d.details()
	value = f"{{font-size:15.5px;line-height:1.55;font-weight:600;color:{INK}}}"
	small = f"{{font-size:14.5px;line-height:1.55;color:{MUTED}}}"
	where = [f"p {t(e.venue)} {value}"]
	if not e.online and e.address:
		where.append(f"p {t(e.address)} {small}")
	if not e.online and e.map_link:
		where.append(f"a.fk-link [href={q(e.map_link)} target=_blank rel=noopener] {t(S('open_map'))}")
	host = p["host"]
	host_name = host.organisation_name if host else info.name
	host_logo = (host.logo if host else info.logo) or None
	host_row = [f"{'a [href=' + q(host.website) + ' target=_blank rel=noopener]' if host and host.website else 'p'} {t(host_name)} {value} :hover{{color:{BLUE}}}"]
	rows = [
		f"aside.fk-details $card {{gap:22px;padding:28px;position:sticky;top:100px}} t{{position:static}}",
		f"  h2 {t(S('details_title'))} $h3",
		*detail_row("calendar", S("details_when"), [f"p {t(e.date)} {value}", f"p {t(e.time)} {small}"]),
		*detail_row("video" if e.online else "pin", S("details_where"), where),
		*detail_row("users", S("details_host"), host_row, logo=(host_logo, host_name) if host_logo else None),
	]
	if e.upcoming:
		rows += [
			f"  div $stack {{gap:10px;padding-top:18px;border-top:1px solid {LINE}}}",
			f"    p {t(S('add_to_calendar'))} {{font-size:12px;font-weight:700;letter-spacing:.1em;text-transform:uppercase;color:{SKY}}}",
			"    div {display:flex;flex-wrap:wrap;gap:10px}",
			f"      a.fk-cal [href={q(p['calendar'])} target=_blank rel=noopener] {t(S('google_calendar'))}",
			f"      a.fk-cal [href={q(calendar_file(e))} download] {t(S('ics_calendar'))}",
		]
		if e.links.register:
			rows.append(f"  {button(e.links.register_label or S('register'), e.links.register, icon='ticket', extra=' {width:100%;box-sizing:border-box}')}")
	rows += share_row(e)
	return rows


SHARE_LINKS = (
	("whatsapp", "share_whatsapp", "https://wa.me/?text={text}%20{url}"),
	("linkedin", "share_linkedin", "https://www.linkedin.com/sharing/share-offsite/?url={url}"),
	("x", "share_x", "https://x.com/intent/post?text={text}&url={url}"),
)


def share_row(e):
	"""Buttons to share the event, and one to copy its link. site.js fills in the address the visitor
	used, so a copy built on any host links correctly."""
	from urllib.parse import quote

	url, text = quote(frappe.utils.get_url(e.href), safe=""), quote(e.title, safe="")
	rows = [
		f"  div {{display:flex;align-items:center;flex-wrap:wrap;gap:8px;padding-top:18px;border-top:1px solid {LINE}}}",
		f"    p {t(S('share'))} {{font-size:14px;font-weight:700;color:{INK};margin-right:4px}}",
	]
	for network, key, address in SHARE_LINKS:
		rows.append(f"    a.fk-soc.fk-soc-sm.fk-soc-{network} [href={q(address.format(url=url, text=text))} target=_blank rel=noopener data-share={network} aria-label={q(S(key))} title={q(S(key))}]")
	rows += [
		f"    button.fk-soc.fk-soc-sm.fk-share-copy.fk-i-link [type=button aria-label={q(S('share_copy'))} title={q(S('share_copy'))}] {{cursor:pointer;background:{BLUE};border:none}}",
		f"    span.fk-share-status [role=status aria-live=polite] {{font-size:13px;font-weight:600;color:{BLUE}}}",
	]
	return rows


def agenda(p):
	if not p["agenda"]:
		return []
	rows = [f"h2 {t(S('agenda_title'))} $h2 {{font-size:28px;margin-top:20px}}", "ol.fk-agenda {display:flex;flex-direction:column;gap:0;margin:0;padding:0;list-style:none}"]
	for item in p["agenda"]:
		rows += [
			"  li.fk-slot {display:grid;grid-template-columns:90px minmax(0,1fr);gap:20px;padding:18px 0} m{grid-template-columns:minmax(0,1fr);gap:4px}",
			f"    p {t(item.time)} {{font-family:Poppins;font-size:15px;font-weight:700;color:{BLUE}}}",
			"    div $stack {gap:4px}",
			f"      h3 {t(item.title)} $h3 {{font-size:17px}}",
			*([f"      p {t(item.speaker.full_name + (' · ' + item.speaker.who if item.speaker.who else ''))} {{font-size:14px;font-weight:600;color:{MUTED}}}"] if item.speaker else []),
			*([f"      p {t(item.description)} $body {{font-size:15px}}"] if item.description else []),
		]
	return rows


def event_body(p):
	content = re.sub(r"\s*\n\s*", " ", p["about"]).replace("\\", "\\\\").replace('"', '\\"')
	article = [
		"article $stack {gap:18px;min-width:0}",
		f"  p {t(S('about_event_eyebrow'))} $eyebrow",
		f"  h2 {t(S('about_event_title'))} $h2 {{font-size:30px}}",
		f'  div.fk-prose "{content}"',
		*indent(agenda(p), 1),
	]
	return [
		f"section $section {{background:#ffffff}} // About the event",
		"  div $wrap {display:grid;grid-template-columns:minmax(0,1.75fr) minmax(0,1fr);gap:56px;align-items:start} t{grid-template-columns:minmax(0,1fr);gap:36px}",
		*indent(article, 2),
		*indent(event_details_card(p), 2),
	]


def recording_section(p, tint):
	e = p["event"]
	if e.upcoming or not p["video"]:
		return []
	frame = f'<iframe src=\\"{p["video"]}\\" title=\\"{escape_html(e.title)}\\" loading=\\"lazy\\" allow=\\"accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen\\" allowfullscreen></iframe>'
	return plain_section([*section_head(S("recording_eyebrow"), S("recording_title"), center=True), f'    div.fk-video "{frame}"'], tint=tint, label="Recording", anchor="recording")


def event_speakers_section(p, tint):
	if not p["speakers"]:
		return []
	e = p["event"]
	title = S("event_speakers_title") if e.upcoming else S("event_speakers_title_past")
	return plain_section([*section_head(S("event_speakers_eyebrow"), title, center=True), *speaker_grid(p["speakers"])], tint=tint, label="Speakers")


def event_sponsors_section(p, tint):
	if not p["sponsors"]:
		return []
	return plain_section([*section_head(S("event_sponsors_eyebrow"), S("event_sponsors_title"), center=True), *logo_row(p["sponsors"], captions=True)], tint=tint, label="Sponsors")


def photos_section(p, tint):
	if p["event"].upcoming or not p["photos"]:
		return []
	rows = ["div.fk-photos $grid3 {gap:16px}"]
	for src, alt, caption in p["photos"]:
		rows += [
			"  figure $stack {gap:8px;margin:0}",
			f"    img [src={q(src)} alt={q(alt)} {dimensions(src)}loading=lazy] {{width:100%;height:auto;aspect-ratio:4 / 3;object-fit:cover;border-radius:16px;display:block}}",
			*([f"    figcaption {t(caption)} {{font-size:14px;color:{MUTED}}}"] if caption else []),
		]
	return plain_section([*section_head(S("photos_eyebrow"), S("photos_title")), *indent(rows, 2)], tint=tint, label="Photos")


def more_events_section(p, tint):
	if not p["more"]:
		return []
	return plain_section([*section_head(S("more_events_eyebrow"), S("more_events_title"), link=(S("all_events"), f"/{d.EVENT_HUB}")), *event_grid(p["more"])], tint=tint, label="More events")


def event_sections(p):
	rows = [*event_hero(p), *event_body(p)]
	light = 1  # the description above is white
	for section in (recording_section, event_speakers_section, event_sponsors_section, photos_section, more_events_section):
		part = section(p, light % 2 == 1)
		if part:
			light += 1
		rows += part
	return [*rows, *cta()]


def page_markup(route, page):
	if page.get("event"):
		return wrap_page(event_sections({**page, "route": route}))
	return wrap_page(layout(route, {**page, "route": route}))


# ---------------------------------------------------------------- theme


TAG = re.compile(r"^(\s*)([a-z][a-z0-9]*)((?:\.[\w-]+)*)(?=[\s\[]|$)")


def decorate(markup):
	"""Add hook classes for the site stylesheet: card hover, button styles."""
	out = []
	for line in markup.split("\n"):
		extra = ""
		if re.search(r"\$card\b", line):
			extra += ".fk-card"
		if re.search(r"\$btn2\b", line):
			extra += ".fk-btn.fk-btn-ghost"
		elif re.search(r"\$btn\b", line):
			extra += ".fk-btn" if "background:" in line.split("$btn", 1)[1] else ".fk-btn.fk-btn-primary"
		if extra:
			line = TAG.sub(lambda m: m.group(1) + m.group(2) + m.group(3) + extra, line, count=1)
		out.append(line)
	return "\n".join(out)


# Community Details > Design: each colour the layout was drawn with, by its field and stylesheet variable.
THEME_COLOURS = {
	"primary_color": (BLUE, "--fk-primary"),
	"accent_color": (SKY, "--fk-accent"),
	"heading_color": (INK, "--fk-heading"),
	"text_color": (MUTED, "--fk-text"),
	"border_color": (LINE, "--fk-border"),
	"tint_color": (TINT, "--fk-tint"),
}
# (field, how the layout writes it in a style, stylesheet variable)
THEME_FONTS = (("heading_font", "font-family:Poppins", "--fk-font-heading"), ("body_font", "font-family:'Open Sans'", "--fk-font-body"))


def rgb(colour):
	return ",".join(str(int(colour[i : i + 2], 16)) for i in (1, 3, 5))


def font_value(name):
	return f"'{name}'" if " " in name else name


def themed(markup):
	"""The layout's markup with the colours and fonts from Community Details > Design."""
	theme = d.theme()
	swaps = {default.upper(): theme[field] for field, (default, _var) in THEME_COLOURS.items() if theme[field] != default.upper()}
	if swaps:
		markup = re.sub(r"#[0-9A-Fa-f]{6}\b", lambda m: swaps.get(m.group(0).upper(), m.group(0)), markup)
		# One pass, so swapped colours (primary for accent and back) are not changed twice.
		shades = {f"rgba({rgb(default)},": f"rgba({rgb(colour)}," for default, colour in swaps.items()}
		markup = re.sub("|".join(map(re.escape, shades)), lambda m: shades[m.group(0)], markup)
	for field, written, _var in THEME_FONTS:
		markup = markup.replace(written, f"font-family:{font_value(theme[field])}")
	return markup


def css_variables(css):
	"""The stylesheet with the theme's colours and fonts as variables, so it never changes with them:
	the defaults are set at its top, and theme_style() overrides them on each page."""
	for _field, (default, var) in THEME_COLOURS.items():
		css = re.sub(re.escape(default), f"var({var})", css, flags=re.I)
		css = css.replace(f"rgba({rgb(default)},", f"rgba(var({var}-rgb),")
	for _field, written, var in THEME_FONTS:
		css = css.replace(written, f"font-family:var({var})")
	return ":root{" + root_variables(d.THEME_DEFAULTS) + "}\n" + css


def root_variables(theme):
	parts = []
	for field, (_default, var) in THEME_COLOURS.items():
		parts += [f"{var}:{theme[field]}", f"{var}-rgb:{rgb(theme[field])}"]
	for field, _written, var in THEME_FONTS:
		parts.append(f"{var}:{font_value(theme[field])}")
	return ";".join(parts)


def theme_style():
	"""A style element setting the stylesheet's variables to the theme, when it differs from the defaults."""
	theme = d.theme()
	if theme == d.THEME_DEFAULTS:
		return ""
	return f"<style>:root{{{root_variables(theme)}}}</style>"


def to_block(markup, is_root=True):
	errors = []
	markup = decorate(themed(markup))
	blocks, _ = expand_page_markup(markup, is_root=is_root, errors=errors)
	if errors:
		frappe.throw(f"Markup errors: {errors[:3]}")
	return blocks


# ---------------------------------------------------------------- search engines


def json_ld(data):
	return f'<script type="application/ld+json">\n{json.dumps(data, indent=1, ensure_ascii=False)}\n</script>'


URL = "{{ frappe.utils.get_url() }}"
ORG_ID = URL + "/#organization"


def absolute(src):
	"""A full URL for a file path from a record; uploads may already be absolute."""
	return src if src.startswith(("http://", "https://")) else URL + src


def absolute_url(route):
	return URL + ("/" if route == "home" else f"/{route}")


def organization():
	info = d.details()
	return {
		"@context": "https://schema.org",
		"@type": "Organization",
		"@id": ORG_ID,
		"name": info.name,
		"alternateName": info.short_name,
		"description": info.description,
		"url": URL + "/",
		**({"logo": absolute(info.logo)} if info.logo else {}),
		**({"email": info.email} if info.email else {}),
		"address": {"@type": "PostalAddress", "addressLocality": info.city, "addressCountry": info.country_code},
		"sameAs": [url for _label, url, _icon in info.socials],
	}


def breadcrumbs(route, page):
	items = [(S("breadcrumb_home"), "/")]
	if page.get("event"):
		items += [(S("breadcrumb_events"), f"/{d.EVENT_HUB}"), (page["h1"], f"/{route}")]
	elif route != "home":
		items.append((page["h1"], f"/{route}"))
	return {
		"@context": "https://schema.org",
		"@type": "BreadcrumbList",
		"itemListElement": [{"@type": "ListItem", "position": i, "name": name, "item": URL + href} for i, (name, href) in enumerate(items, 1)],
	}


def event_schema(route, page):
	"""schema.org Event data, which search engines use for event listings."""
	e = page["event"]
	info = d.details()
	if e.online:
		location = {"@type": "VirtualLocation", "url": e.links.register or absolute_url(route)}
	else:
		location = {"@type": "Place", "name": e.venue, "address": {"@type": "PostalAddress", "streetAddress": e.address or e.venue, "addressLocality": info.city, "addressCountry": info.country_code}}
	host = page["host"]
	data = {
		"@context": "https://schema.org",
		"@type": "Event",
		"name": e.title,
		"description": page["description"],
		"startDate": e.start.isoformat(),
		"endDate": e.end.isoformat(),
		"eventStatus": "https://schema.org/EventScheduled",
		"eventAttendanceMode": "https://schema.org/" + ("OnlineEventAttendanceMode" if e.online else "OfflineEventAttendanceMode"),
		"location": location,
		"url": absolute_url(route),
		"organizer": {"@type": "Organization", "name": host.organisation_name, **({"url": host.website} if host.website else {})} if host else {"@id": ORG_ID},
	}
	if e.banner:
		data["image"] = [absolute(d.share_image(e.banner))]
	if page["speakers"]:
		data["performer"] = [{"@type": "Person", "name": s.full_name, **({"jobTitle": s.role} if s.role else {})} for s in page["speakers"]]
	if page["sponsors"]:
		data["sponsor"] = [{"@type": "Organization", "name": o.organisation_name, **({"url": o.website} if o.website else {})} for o in page["sponsors"]]
	if e.links.register:
		data["offers"] = {"@type": "Offer", "url": e.links.register, "availability": "https://schema.org/InStock" if e.upcoming else "https://schema.org/SoldOut", "validFrom": e.start.date().isoformat()}
	return data


def page_schema(route, page):
	scripts = [breadcrumbs(route, page)]
	if route == "home":
		scripts.append({"@context": "https://schema.org", "@type": "WebSite", "name": d.details().name, "url": URL + "/", "publisher": {"@id": ORG_ID}})
	if page.get("event"):
		scripts.append(event_schema(route, page))
	if page.get("faqs") and "FAQ" in chosen_sections(route, page):
		scripts.append(
			{
				"@context": "https://schema.org",
				"@type": "FAQPage",
				"mainEntity": [{"@type": "Question", "name": qn, "acceptedAnswer": {"@type": "Answer", "text": answer}} for qn, answer in page["faqs"]],
			}
		)
	return scripts


def social_meta(route):
	info = d.details()
	return "\n".join(
		[
			f'<meta property="og:site_name" content="{escape_html(info.name)}">',
			f'<meta property="og:url" content="{absolute_url(route)}">',
			f'<meta property="og:locale" content="en_{info.country_code}">',
			'<meta name="twitter:card" content="summary_large_image">',
		]
	)


# ---------------------------------------------------------------- stylesheet, script and fonts

# The shared styles and script live in two static files that browsers download once and cache. run()
# writes them; the ?v= hash changes whenever their content does, so visitors never get a stale copy.
ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "site")
ASSETS_URL = f"/assets/{d.APP}/site"
FONTS_URL = f"/assets/{d.APP}/fonts"
# Builder links any font a page uses from Google Fonts unless a User Font of that name exists. These
# records stop that; the full set of weights is declared in site.css.
SELF_HOSTED_FONTS = {"Open Sans": "open-sans-latin-var.woff2", "Poppins": "poppins-latin-400.woff2"}


def ensure_fonts():
	for name, file in SELF_HOSTED_FONTS.items():
		url = f"{FONTS_URL}/{file}"
		if frappe.db.get_value("User Font", name, "font_file") != url:
			doc = frappe.get_doc("User Font", name) if frappe.db.exists("User Font", name) else frappe.new_doc("User Font")
			doc.update({"font_name": name, "font_file": url})
			doc.save(ignore_permissions=True)


def site_assets():
	return {"site.css": css_variables(SITE_CSS.strip()) + "\n", "site.js": SITE_JS.strip() + "\n"}


def write_site_assets():
	os.makedirs(ASSETS_DIR, exist_ok=True)
	for name, text in site_assets().items():
		path = os.path.join(ASSETS_DIR, name)
		# The committed files already match on a deployed bench, whose app folder may be read-only.
		if os.path.exists(path) and open(path).read() == text:
			continue
		with open(path, "w") as f:
			f.write(text)


def asset_tags():
	version = hashlib.md5("".join(site_assets().values()).encode()).hexdigest()[:10]
	theme = d.theme()
	fonts = (["open-sans-latin-var.woff2"] if theme["body_font"] == "Open Sans" else []) + (["poppins-latin-700.woff2"] if theme["heading_font"] == "Poppins" else [])
	return (
		# Reveal effects only start once this class is set; setting it before the stylesheet applies
		# avoids content flashing and then disappearing.
		'<script>if ("IntersectionObserver" in window) document.documentElement.classList.add("fk-js")</script>'
		+ "".join(f'<link rel="preload" href="{FONTS_URL}/{file}" as="font" type="font/woff2" crossorigin>' for file in fonts)
		+ f'<link rel="stylesheet" href="{ASSETS_URL}/site.css?v={version}">'
		+ f'<script src="{ASSETS_URL}/site.js?v={version}" defer></script>'
	)


def js_string(value):
	"""A JavaScript value that is also safe inside a <script> element."""
	return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def site_text_script():
	"""The wording and menu highlighting site.js uses, from Community Details."""
	keys = {"shareCopied": "share_copied"}
	return f"<script>window.fkText = {js_string({name: S(key) for name, key in keys.items()})}; window.fkNav = {js_string(d.details().nav_highlight)};</script>"


def head_html(route, page):
	parts = [social_meta(route), *(json_ld(s) for s in page_schema(route, page)), site_text_script(), asset_tags(), theme_style()]
	if page.get("event"):
		parts.append(f'<link rel="alternate" type="text/calendar" title="{escape_html(page["h1"])}" href="{calendar_file(page["event"])}">')
	return "\n".join(parts)


# ---------------------------------------------------------------- writing the pages


def stable_ids(block, path):
	# Pages reference component children by blockId, and a running web server can hold the previous
	# component in its document cache, so ids must not change on rebuild.
	block["blockId"] = hashlib.md5(path.encode()).hexdigest()[:9]
	for index, child in enumerate(block.get("children") or []):
		stable_ids(child, f"{path}/{index}")


def upsert_component(component_id, name, markup):
	block = to_block("\n".join(markup), is_root=False)[0]
	stable_ids(block, component_id)
	exists = frappe.db.exists("Builder Component", component_id)
	frappe.clear_document_cache("Builder Component", component_id)
	doc = frappe.get_doc("Builder Component", component_id) if exists else frappe.new_doc("Builder Component")
	doc.update({"component_id": component_id, "component_name": name, "block": json.dumps(block)})
	doc.save(ignore_permissions=True)
	frappe.clear_document_cache("Builder Component", component_id)


def upsert_page(route, page):
	info = d.details()
	blocks = to_block(page_markup(route, page))
	# Pin the header and footer versions saved just now. Builder renders a page with the component
	# versions pinned in its blocks, so without this a change to the header alone (a menu item, the
	# logo) would leave every page showing the header it was last saved with.
	pins = {}
	walk_blocks(blocks, lambda block: pin_block(block, set(), pins))
	blocks = json.dumps(blocks)
	name = our_page(route)
	if name:
		frappe.clear_document_cache("Builder Page", name)
	doc = frappe.get_doc("Builder Page", name) if name else frappe.new_doc("Builder Page")
	# Each event shows its own banner; every other page shares the site's branded card.
	image = page.get("share_image") or info.share_image
	doc.update(
		{
			"page_title": page["title"],
			"route": route,
			"project_folder": folder_for(route),
			"blocks": blocks,
			"draft_blocks": None,
			"published": 1,
			"meta_description": page["description"],
			"meta_image": d.share_image(image) if image else None,
			"favicon": info.favicon,
			"language": "en",
			"head_html": head_html(route, page),
			# The not-found page is served for missing addresses only: never listed or indexed itself.
			"disable_indexing": int(route == NOT_FOUND),
		}
	)
	doc.save(ignore_permissions=True)
	return doc.name


def site_settings(pages):
	frappe.db.set_single_value("Builder Settings", "home_page", "home")
	# The site is designed light-only; auto dark mode would dim every image for dark-mode visitors.
	frappe.db.set_single_value("Builder Settings", "disable_auto_dark_mode", 1)
	frappe.db.set_single_value("Builder Settings", "head_html", json_ld(organization()))
	website = frappe.get_single("Website Settings")
	website.home_page = "home"
	website.robots_txt = d.details().robots_txt.replace("{url}", frappe.utils.get_url())
	# A page that exists must not redirect away. Events unticked in the desk send visitors to the
	# events page for now (302: temporary, so search engines keep the address).
	hidden = d.hidden_routes()
	website.route_redirects = [r for r in website.route_redirects if r.source not in {*pages, *hidden}]
	for source, target in hidden.items():
		website.append("route_redirects", {"source": source, "target": target, "redirect_http_status": 302})
	website.save(ignore_permissions=True)


# Pages this app builds live in these Builder project folders: the site pages in one, the event
# pages in "Events" so they do not crowd the list. Only pages in them are ever changed or deleted
# here: pages from Buzz (its events list and event page) and pages made by hand are left alone.
FOLDER = "frappe_kenya"
EVENTS_FOLDER = "Events"
FOLDERS = [FOLDER, EVENTS_FOLDER]


def folder_for(route):
	return EVENTS_FOLDER if route.startswith("events/") else FOLDER


def our_page(route):
	"""The name of this app's Builder Page at `route`, or None. A page at the route outside every
	project folder (built before folders were used) is adopted."""
	name = frappe.db.get_value("Builder Page", {"route": route, "project_folder": ["in", FOLDERS]})
	if not name:
		name = frappe.db.get_value("Builder Page", {"route": route, "project_folder": ["is", "not set"]})
	return name


def ensure_folder():
	for folder in FOLDERS:
		if not frappe.db.exists("Builder Project Folder", folder):
			frappe.get_doc({"doctype": "Builder Project Folder", "folder_name": folder}).insert(ignore_permissions=True, ignore_if_duplicate=True)


def retire_pages(pages):
	"""Delete this app's pages that are no longer built: an event unpublished, deleted or moved in
	Buzz, or a Community Page deleted."""
	for page in frappe.get_all("Builder Page", filters={"project_folder": ["in", FOLDERS]}, fields=["name", "route"]):
		if page.route not in pages:
			frappe.delete_doc("Builder Page", page.name, ignore_permissions=True, force=True)


def remove_buzz_pages(pages):
	"""Delete Buzz's own Builder pages at addresses this app builds: its events list at /events and
	its dynamic event page at /events/:route. Builder restores them on every migrate, and this
	build runs after, so they never stay in the Builder page list."""
	for page in frappe.get_all("Builder Page", filters={"project_folder": ["not in", FOLDERS]}, fields=["name", "route", "project_folder"]):
		if page.project_folder and (page.route in pages or page.route.startswith("events/")):
			frappe.delete_doc("Builder Page", page.name, ignore_permissions=True, force=True)


def run():
	"""Build every page. One build at a time: a migrate and a queued rebuild that overlap would both
	save the header and pages, and the second would fail on the records the first just changed."""
	with filelock("frappe_kenya_rebuild", timeout=300):
		frappe.db.commit()  # read what the build before this one saved, not an older snapshot
		_run()


def _run():
	pages = {**d.site_pages(), **d.event_pages()}
	write_site_assets()
	ensure_fonts()
	ensure_folder()
	retire_pages(pages)
	remove_buzz_pages(pages)
	upsert_component("fk-header", "Site Header", header_markup())
	upsert_component("fk-footer", "Site Footer", footer_markup())
	names = [upsert_page(route, page) for route, page in pages.items()]
	site_settings(pages)
	d.remember_upcoming()
	frappe.db.commit()
	clear_caches()
	# bench execute commits once more after run(); clear again then so nothing cached mid-build survives.
	frappe.db.after_commit.add(clear_caches)
	print(f"Built {len(names)} pages")


def rebuild():
	"""Rebuild the pages on install and on every migrate, so a deploy keeps the site current."""
	run()


def clear_caches():
	frappe.clear_cache()
	clear_website_cache()
