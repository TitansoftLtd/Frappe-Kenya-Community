"""The site's stylesheet and script, written to public/site by build.write_site_assets.

Colours are written as the layout's default theme colours (see build.THEME_COLOURS); build.css_variables
turns each into a CSS variable, so Community Details > Design changes them without a new stylesheet.
"""


def svg_mask(body, width="2"):
	svg = (
		"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' "
		f"stroke-width='{width}' stroke-linecap='round' stroke-linejoin='round'>{body}</svg>"
	)
	return 'url("data:image/svg+xml,' + svg.replace("<", "%3C").replace(">", "%3E").replace('"', "'") + '")'


def fill_mask(path):
	svg = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><path d='{path}'/></svg>"
	return 'url("data:image/svg+xml,' + svg.replace("<", "%3C").replace(">", "%3E") + '")'


# Line icons, by the names the Icon fields offer (and a few the layout uses itself).
ICONS = {
	"award": "<circle cx='12' cy='8' r='7'/><path d='M8.21 13.89L7 23l5-3 5 3-1.21-9.12'/>",
	"book": "<path d='M4 19.5A2.5 2.5 0 0 1 6.5 17H20'/><path d='M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z'/>",
	"calendar": "<rect x='3' y='4' width='18' height='18' rx='2' ry='2'/><path d='M16 2v4M8 2v4M3 10h18'/>",
	"chart": "<path d='M12 20V10M18 20V4M6 20v-4'/>",
	"clock": "<circle cx='12' cy='12' r='10'/><path d='M12 6v6l4 2'/>",
	"code": "<path d='M16 18l6-6-6-6M8 6l-6 6 6 6'/>",
	"database": "<ellipse cx='12' cy='5' rx='9' ry='3'/><path d='M21 12c0 1.66-4 3-9 3s-9-1.34-9-3'/><path d='M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5'/>",
	"globe": "<circle cx='12' cy='12' r='10'/><path d='M2 12h20'/><path d='M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z'/>",
	"heart": "<path d='M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z'/>",
	"layers": "<path d='M12 2L2 7l10 5 10-5-10-5z'/><path d='M2 17l10 5 10-5M2 12l10 5 10-5'/>",
	"link": "<path d='M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71'/><path d='M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71'/>",
	"map": "<path d='M1 6v16l7-4 8 4 7-4V2l-7 4-8-4-7 4z'/><path d='M8 2v16M16 6v16'/>",
	"message": "<path d='M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z'/>",
	"mic": "<path d='M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z'/><path d='M19 10v2a7 7 0 0 1-14 0v-2M12 19v4M8 23h8'/>",
	"pin": "<path d='M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z'/><circle cx='12' cy='10' r='3'/>",
	"rocket": "<path d='M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09z'/><path d='M12 15l-3-3a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.35 22.35 0 0 1-4 2z'/><path d='M9 12H4s.55-3.03 2-4c1.62-1.08 5 0 5 0M12 15v5s3.03-.55 4-2c1.08-1.62 0-5 0-5'/>",
	"shield": "<path d='M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z'/>",
	"star": "<path d='M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z'/>",
	"tool": "<path d='M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z'/>",
	"trending": "<path d='M23 6l-9.5 9.5-5-5L1 18'/><path d='M17 6h6v6'/>",
	"users": "<path d='M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2'/><circle cx='9' cy='7' r='4'/><path d='M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75'/>",
	"video": "<path d='M23 7l-7 5 7 5V7z'/><rect x='1' y='5' width='15' height='14' rx='2' ry='2'/>",
	"zap": "<path d='M13 2L3 14h9l-1 8 10-12h-9l1-8z'/>",
	"mail": "<path d='M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z'/><path d='M22 6l-10 7L2 6'/>",
	"phone": "<path d='M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z'/>",
	"ticket": "<path d='M2 9a3 3 0 0 1 0 6v2a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-2a3 3 0 0 1 0-6V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2z'/><path d='M13 5v2M13 17v2M13 11v2'/>",
	"play": "<path d='M5 3l14 9-14 9V3z'/>",
	"file": "<path d='M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z'/><path d='M14 2v6h6M16 13H8M16 17H8M10 9H8'/>",
}

BRANDS = {
	"linkedin": "M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z",
	"x": "M18.901 1.153h3.68l-8.04 9.19L24 22.846h-7.406l-5.8-7.584-6.638 7.584H.474l8.6-9.83L0 1.154h7.594l5.243 6.932ZM17.61 20.644h2.039L6.486 3.24H4.298Z",
	"youtube": "M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z",
	"github": "M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12",
	"whatsapp": "M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z",
	"telegram": "M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0a12 12 0 0 0-.056 0zm4.962 7.224c.1-.002.321.023.465.14a.506.506 0 0 1 .171.325c.016.093.036.306.02.472-.18 1.898-.962 6.502-1.36 8.627-.168.9-.499 1.201-.82 1.23-.696.065-1.225-.46-1.9-.902-1.056-.693-1.653-1.124-2.678-1.8-1.185-.78-.417-1.21.258-1.91.177-.184 3.247-2.977 3.307-3.23.007-.032.014-.15-.056-.212s-.174-.041-.249-.024c-.106.024-1.793 1.14-5.061 3.345-.48.33-.913.49-1.302.48-.428-.008-1.252-.241-1.865-.44-.752-.245-1.349-.374-1.297-.789.027-.216.325-.437.893-.663 3.498-1.524 5.83-2.529 6.998-3.014 3.332-1.386 4.025-1.627 4.476-1.635z",
}
BRAND_MASKS = {name: fill_mask(path) for name, path in BRANDS.items()}
BRAND_MASKS["instagram"] = svg_mask("<rect x='2' y='2' width='20' height='20' rx='5' ry='5'/><path d='M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z'/><path d='M17.5 6.5h.01'/>", "2.4")

ICON_CSS = "".join(f".fk-i-{name}::before{{-webkit-mask-image:{svg_mask(body)};mask-image:{svg_mask(body)}}}" for name, body in ICONS.items())
# Each network in its own colours, as people know its icon.
BRAND_COLOURS = {
	"linkedin": "#0A66C2",
	"x": "#000000",
	"youtube": "#FF0000",
	"github": "#24292F",
	"whatsapp": "#25D366",
	"telegram": "#229ED9",
	"instagram": "radial-gradient(circle at 30% 107%,#FDF497 0%,#FDF497 5%,#FD5949 45%,#D6249F 60%,#285AEB 90%)",
}
SOCIAL_CSS = "".join(f".fk-soc-{name}::before{{-webkit-mask-image:{mask};mask-image:{mask}}}" for name, mask in BRAND_MASKS.items()) + "".join(
	f".fk-soc-{name}{{background:{colour}}}" for name, colour in BRAND_COLOURS.items()
)
MASK = "-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;-webkit-mask-position:center;mask-position:center;-webkit-mask-size:contain;mask-size:contain"
CHECK = svg_mask("<path d='M20 6L9 17l-5-5'/>", "3.5").replace("stroke='black'", "stroke='%230289F7'")
PLUS = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 14 14'%3E%3Cpath d='M7 1v12M1 7h12' stroke='%230289F7' stroke-width='2' stroke-linecap='round'/%3E%3C/svg%3E\")"
PLUS_WHITE = PLUS.replace("%230289F7", "%23ffffff")

SITE_CSS = (
	"""
@font-face{font-family:"Open Sans";font-style:normal;font-weight:300 800;font-display:swap;src:url(/assets/frappe_kenya/fonts/open-sans-latin-var.woff2) format("woff2")}
@font-face{font-family:"Poppins";font-style:normal;font-weight:400;font-display:swap;src:url(/assets/frappe_kenya/fonts/poppins-latin-400.woff2) format("woff2")}
@font-face{font-family:"Poppins";font-style:normal;font-weight:600;font-display:swap;src:url(/assets/frappe_kenya/fonts/poppins-latin-600.woff2) format("woff2")}
@font-face{font-family:"Poppins";font-style:normal;font-weight:700;font-display:swap;src:url(/assets/frappe_kenya/fonts/poppins-latin-700.woff2) format("woff2")}
html{scroll-behavior:smooth}
::selection{background:rgba(2,137,247,.2)}
/* Header: frosted, with a thin stripe in the colours of the Kenyan flag along its top edge. */
.fk-header{background:rgba(255,255,255,.92)!important;-webkit-backdrop-filter:saturate(180%) blur(12px);backdrop-filter:saturate(180%) blur(12px)}
.fk-flag{width:100%;height:4px;background:linear-gradient(90deg,#111827 0 50%,#0289F7 50% 100%)}
.fk-nav a{position:relative}
.fk-nav a::after{content:"";position:absolute;left:0;right:0;bottom:-6px;height:2px;border-radius:2px;background:#0289F7;transform:scaleX(0);transition:transform .25s ease}
.fk-nav a:hover::after,.fk-nav a.fk-active::after{transform:scaleX(1)}
.fk-nav a.fk-active{color:#0270C9!important}
.fk-drop{position:static;display:flex;align-items:center;padding:30px 0;margin:-30px 0}
.fk-drop-link{display:inline-flex!important;align-items:center;gap:6px}
.fk-drop-link::before{content:"";order:2;width:9px;height:9px;background:currentColor;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E") no-repeat center/contain;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E") no-repeat center/contain;transition:transform .25s ease}
.fk-drop:hover .fk-drop-link::before,.fk-drop:focus-within .fk-drop-link::before{transform:rotate(180deg)}
.fk-mega{position:absolute;left:50%;top:100%;width:min(800px,calc(100vw - 48px));padding-top:8px;opacity:0;visibility:hidden;transform:translate(-50%,8px);transition:opacity .2s ease,transform .2s ease,visibility .2s;z-index:60}
.fk-drop:hover .fk-mega,.fk-drop:focus-within .fk-mega{opacity:1;visibility:visible;transform:translate(-50%,0)}
.fk-mega-inner{display:grid;padding:8px;background:#ffffff;border:1px solid #E3E8EF;border-radius:20px;box-shadow:0 30px 60px -24px rgba(17,24,39,.45)}
.fk-mega a::after{display:none!important}
.fk-mega .fk-mega-side{display:grid!important;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:20px;align-items:center;padding:24px 22px 24px 28px;border-radius:14px;background:radial-gradient(420px 260px at 100% 0%,rgba(2,137,247,.4),transparent 60%),linear-gradient(160deg,#111827 0%,#0270C9 130%)}
.fk-mega .fk-mega-intro{display:flex!important;flex-direction:column;gap:8px}
.fk-mega-title{font-family:Poppins;font-size:19px;font-weight:600;line-height:1.3;color:#ffffff}
.fk-mega-text{font-size:13.5px;line-height:1.55;color:rgba(255,255,255,.75)}
.fk-mega-grid{display:grid!important;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;align-content:center}
.fk-mega-tile{display:flex!important;flex-direction:column;align-items:center;gap:7px;padding:10px 4px;border-radius:12px;text-align:center;font-size:12.5px;font-weight:600;line-height:1.25;color:#ffffff!important;text-decoration:none;transition:background .2s ease,transform .2s ease}
.fk-mega-tile:hover{background:rgba(255,255,255,.08);transform:translateY(-2px)}
.fk-mega-tile img{border-radius:9px}
.fk-mega-tile .fk-app-ico{width:36px;height:36px;border-radius:9px}
.fk-mega-btn{align-self:flex-start;display:inline-flex;align-items:center;margin-top:6px;padding:10px 18px;border-radius:999px;background:#ffffff;color:#111827!important;font-weight:700;font-size:13.5px;text-decoration:none;white-space:nowrap;transition:transform .2s ease}
.fk-mega-btn:hover{transform:translateY(-2px)}
.fk-mega-tabs{display:flex!important;flex-direction:column;align-items:flex-start;gap:8px;margin-top:6px}
.fk-mega-tabs .fk-mega-btn{margin-top:0}
.fk-mega-tab:not(.fk-on){background:transparent;color:#ffffff!important;box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.45)}
.fk-mega-tab:not(.fk-on):hover{box-shadow:inset 0 0 0 1.5px #ffffff}
.fk-mega-grid.fk-off{display:none!important}
.fk-drop-small{position:relative}
.fk-menu{position:absolute;left:50%;top:100%;min-width:220px;margin-top:-18px;padding-top:8px;opacity:0;visibility:hidden;transform:translate(-50%,8px);transition:opacity .2s ease,transform .2s ease,visibility .2s;z-index:60}
.fk-drop:hover .fk-menu,.fk-drop:focus-within .fk-menu{opacity:1;visibility:visible;transform:translate(-50%,0)}
.fk-menu-inner{display:flex!important;flex-direction:column;padding:8px;background:#ffffff;border:1px solid #E3E8EF;border-radius:16px;box-shadow:0 24px 48px -20px rgba(17,24,39,.35)}
.fk-menu a::after{display:none!important}
.fk-menu-link{display:block;padding:10px 14px;border-radius:10px;font-size:14.5px;font-weight:600;color:#111827!important;text-decoration:none;white-space:nowrap;transition:background .2s ease,color .2s ease}
.fk-menu-link:hover{background:#F3F8FE;color:#0270C9!important}
.fk-nav-sub{display:none!important}
@media (max-width:1023px){.fk-drop{padding:0;margin:0}.fk-mega{display:none}.fk-drop-link::before{display:none}.fk-menu{display:none}.fk-nav-sub{display:inline!important}}
@media (min-width:768px) and (max-width:1023px){.fk-header>div:last-child{flex-wrap:wrap;row-gap:6px}.fk-nav{order:3;width:100%}}
@media (max-width:1023px){.fk-nav a{padding:12px 2px}.fk-nav a::after{bottom:4px}}
/* Buttons and cards. */
.fk-btn{transition:transform .2s ease,box-shadow .2s ease,background-color .2s ease,border-color .2s ease}
.fk-btn:hover{transform:translateY(-2px)}
.fk-btn-primary{background:linear-gradient(135deg,#0270C9 0%,#0289F7 100%)!important;box-shadow:0 10px 24px -12px rgba(2,112,201,.75)}
.fk-btn-primary:hover{box-shadow:0 16px 30px -12px rgba(2,112,201,.85)}
.fk-btn-ghost:hover{border-color:#0270C9!important}
.fk-bi::before{content:"";width:17px;height:17px;flex:none;background:currentColor;"""
	+ MASK
	+ """}
.fk-card{position:relative;transition:transform .25s ease,box-shadow .25s ease,border-color .25s ease}
.fk-card:hover{box-shadow:0 22px 44px -26px rgba(17,24,39,.4)}
a.fk-card:hover,.fk-speaker:hover{transform:translateY(-4px);border-color:rgba(2,137,247,.3)!important}
/* Top of the page: soft blue light and a dotted grid. */
.fk-hero{position:relative;overflow:hidden;background:radial-gradient(760px 420px at 8% 0%,rgba(2,137,247,.16),transparent 60%),radial-gradient(760px 420px at 96% 10%,rgba(2,137,247,.12),transparent 60%),linear-gradient(180deg,#F3F8FE 0%,rgba(2,137,247,.08) 100%)!important}
.fk-hero::after{content:"";position:absolute;inset:0;pointer-events:none;background-image:radial-gradient(rgba(2,112,201,.15) 1.2px,transparent 1.2px);background-size:22px 22px;-webkit-mask-image:linear-gradient(to right,#000,rgba(17,24,39,.2) 50%,#000);mask-image:linear-gradient(to right,#000,rgba(17,24,39,.2) 50%,#000)}
.fk-hero-centre .fk-pill,.fk-hero-text-centre .fk-pill{align-self:center}
.fk-pill{display:inline-flex!important;align-items:center;gap:8px;align-self:flex-start;padding:7px 14px 7px 12px;border-radius:999px;background:#ffffff;border:1px solid rgba(2,137,247,.22);box-shadow:0 4px 14px -8px rgba(2,112,201,.35)}
.fk-pill::before{content:"";width:8px;height:8px;border-radius:50%;background:#0289F7;box-shadow:0 0 0 4px rgba(2,137,247,.18)}
.fk-hero-img,.fk-cover{box-shadow:0 40px 80px -36px rgba(17,24,39,.5)}
.fk-hero-frame{width:100%}
.fk-hero-frame .fk-hero-img{transform:rotate(1.2deg);border:6px solid #ffffff;box-sizing:border-box}
.fk-float{position:absolute;left:-24px;bottom:-64px;display:flex!important;flex-direction:column;gap:3px;max-width:290px;padding:14px 18px 15px 16px;border-radius:16px;background:#ffffff;border-left:4px solid #0289F7;box-shadow:0 24px 50px -22px rgba(17,24,39,.45);text-decoration:none;transition:transform .25s ease;animation:fk-up 1s cubic-bezier(.2,.7,.2,1) .5s both}
.fk-float:hover{transform:translateY(-3px)}
.fk-float-label{font-size:11px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#0289F7}
.fk-float-title{font-family:Poppins;font-size:15.5px;font-weight:600;line-height:1.3;color:#111827}
.fk-float-date{font-size:13px;font-weight:600;color:#4B5563}
.fk-rot{display:flex!important;flex-direction:column;gap:14px;padding:10px 0;-webkit-mask-image:linear-gradient(to right,transparent,#000 9%,#000 91%,transparent);mask-image:linear-gradient(to right,transparent,#000 9%,#000 91%,transparent)}
.fk-rot-row{overflow:hidden;padding:6px 0}
.fk-rot-track{display:flex!important;gap:14px;width:max-content;animation:fk-rot 55s linear infinite}
.fk-rot-row:nth-child(2) .fk-rot-track{animation-duration:65s}
.fk-rot-row:nth-child(3) .fk-rot-track{animation-duration:50s}
.fk-rot-row:nth-child(4) .fk-rot-track{animation-duration:70s}
.fk-rot-rev .fk-rot-track{animation-direction:reverse}
.fk-rot:hover .fk-rot-track{animation-play-state:paused}
@keyframes fk-rot{from{transform:translateX(0)}to{transform:translateX(calc(-50% - 7px))}}
.fk-rot-tile{display:flex!important;align-items:center;gap:12px;flex:none;padding:12px 20px 12px 12px;border-radius:16px;background:#ffffff;border:1px solid #E3E8EF;box-shadow:0 12px 26px -20px rgba(17,24,39,.4);text-decoration:none;white-space:nowrap;font-family:Poppins;font-size:15px;font-weight:600;color:#111827;transition:border-color .2s ease,transform .2s ease}
.fk-rot-tile:hover{border-color:#0270C9;transform:translateY(-2px)}
.fk-rot-tile img{border-radius:10px}
.fk-rot-tile .fk-app-ico{width:44px;height:44px;border-radius:11px}
.fk-rot-wrap{animation:fk-up 1s cubic-bezier(.2,.7,.2,1) .25s both}
@media (max-width:1023px){.fk-rot-wrap{order:2}}
@media (prefers-reduced-motion: reduce){.fk-rot-track{animation:none}.fk-rot-row{overflow-x:auto}}
.fk-empty-row .fk-icon{margin:0}
.fk-facts{grid-column:1 / -1;border:1px solid #E3E8EF;box-shadow:0 24px 50px -34px rgba(17,24,39,.4)}
.fk-fact+.fk-fact{border-left:1px solid #E3E8EF}
.fk-fact .fk-icon{margin:0}
@media (max-width:767px){.fk-fact+.fk-fact{border-left:none;border-top:1px solid #E3E8EF}}
.fk-event-cover .fk-cover{border-radius:22px}
.fk-prose p:empty{display:none}
.fk-dark{position:relative;overflow:hidden;background:radial-gradient(640px 360px at 100% 0%,rgba(2,137,247,.35),transparent 60%),radial-gradient(520px 320px at 0% 100%,rgba(2,137,247,.18),transparent 60%),#111827!important}
.fk-dark h2.__text_block__,.fk-dark .fk-app h3.__text_block__{color:#ffffff!important}
.fk-dark .__text_block__{color:rgba(255,255,255,.72)!important}
.fk-dark .__text_block__:first-child:not(.fk-app){color:#0289F7!important}
.fk-dark .fk-app{background:rgba(255,255,255,.05)!important;border-color:rgba(255,255,255,.12)!important;align-items:center!important;text-align:center!important}
.fk-dark a.fk-app:hover{background:rgba(255,255,255,.09)!important;border-color:#0289F7!important}
.fk-dark .fk-app .fk-app-more{color:#ffffff!important}
.fk-dark .fk-app img{background:#ffffff;border-radius:10px;padding:4px;box-sizing:border-box}
@media (max-width:1023px){.fk-float{left:16px;bottom:-24px}}
@media (max-width:767px){.fk-hero-frame .fk-hero-img{transform:none}.fk-float{position:relative;left:auto;bottom:auto;margin-top:-28px;margin-left:16px;align-self:flex-start}.fk-hero-frame{flex-direction:column}}
@keyframes fk-up{from{opacity:0;transform:translateY(22px)}to{opacity:1;transform:none}}
.fk-hero .fk-pill,.fk-hero h1,.fk-hero h1~p,.fk-hero h1~div{animation:fk-up .8s cubic-bezier(.2,.7,.2,1) both}
.fk-hero h1{animation-delay:.1s}.fk-hero h1~p{animation-delay:.2s}.fk-hero h1~div{animation-delay:.3s}
.fk-spot,.fk-hero-img,.fk-event-cover{animation:fk-up 1s cubic-bezier(.2,.7,.2,1) .25s both}
/* Event cards. */
.fk-event-media{position:relative;overflow:hidden;background:#111827}
.fk-banner{display:block;width:100%;height:auto;aspect-ratio:8 / 3;object-fit:cover;transition:transform .5s ease}
.fk-event:hover .fk-banner,.fk-spot:hover .fk-banner{transform:scale(1.04)}
.fk-event-media img.fk-banner{object-fit:contain;background:var(--fk-tint,#F3F8FE)}
.fk-banner-blank{display:flex!important;align-items:flex-end;padding:18px 20px;box-sizing:border-box;background:radial-gradient(400px 200px at 100% 0%,rgba(2,137,247,.55),transparent 60%),linear-gradient(135deg,#111827 0%,#0270C9 100%)}
.fk-banner-blank span{font-family:Poppins;font-size:22px;font-weight:700;color:#ffffff;letter-spacing:.02em}
.fk-date{position:absolute;top:14px;left:14px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;width:58px;height:62px;border-radius:14px;background:#ffffff;box-shadow:0 10px 24px -10px rgba(17,24,39,.45)}
.fk-past .fk-banner{filter:saturate(.75)}
.fk-chip{display:inline-flex!important;align-items:center;padding:4px 11px;border-radius:999px;background:rgba(2,137,247,.1);color:#0270C9;font-size:12.5px;font-weight:700;line-height:1.4}
.fk-chip-soft{background:rgba(17,24,39,.05);color:#4B5563}
.fk-chip-past{background:rgba(17,24,39,.05);color:#4B5563}
.fk-chip-live{background:rgba(2,137,247,.1);color:#0270C9}
.fk-chip-live::before{content:"";width:7px;height:7px;margin-right:7px;border-radius:50%;background:#0289F7;box-shadow:0 0 0 3px rgba(2,137,247,.2)}
.fk-meta{display:flex!important;align-items:flex-start;gap:9px;font-size:14.5px;line-height:1.5;font-weight:600;color:#111827}
.fk-meta::before{content:"";flex:none;width:17px;height:17px;margin-top:2px;background:#0289F7;"""
	+ MASK
	+ """}
.fk-meta-lg{font-size:16px}
.fk-meta-lg::before{width:19px;height:19px}
.fk-clamp{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.fk-more{margin-top:auto;padding-top:6px;font-weight:700;font-size:15px;color:#0270C9}
.fk-event .fk-more::after{content:" →";transition:margin .2s ease}
.fk-spot{box-shadow:0 40px 80px -36px rgba(17,24,39,.5);border:1px solid rgba(2,137,247,.22);transition:transform .3s ease}
.fk-spot:hover{transform:translateY(-4px)}
.fk-spot-badge{position:absolute;top:14px;right:14px;padding:6px 12px;border-radius:999px;background:#0289F7;color:#ffffff;font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;box-shadow:0 8px 18px -8px rgba(17,24,39,.5)}
.fk-cover{display:block;width:100%;height:auto;border-radius:24px;aspect-ratio:auto}
.fk-event-cover .fk-banner-blank{aspect-ratio:8 / 3;border-radius:24px}
.fk-all{display:inline-flex;align-items:center;gap:8px;padding:10px 20px;border-radius:999px;border:1.5px solid #0270C9;color:#0270C9!important;font-weight:700;font-size:14.5px;text-decoration:none;white-space:nowrap;transition:background .2s ease,color .2s ease}
.fk-all:hover{background:#0270C9;color:#ffffff!important}
.fk-all::after{content:"→"}
/* Icons: a line icon in a tile. */
.fk-icon{display:inline-flex!important;align-items:center;justify-content:center;flex:none;width:50px;height:50px;border-radius:14px;margin-bottom:6px;background:linear-gradient(135deg,#0270C9,#0289F7);box-shadow:0 10px 22px -12px rgba(2,112,201,.8)}
.fk-icon::before{content:"";width:23px;height:23px;background:#ffffff;"""
	+ MASK
	+ """}
.fk-icon-sm{width:38px;height:38px;border-radius:11px;margin:0}
.fk-icon-sm::before{width:18px;height:18px}
.fk-card:hover .fk-icon{transform:rotate(-6deg) scale(1.06)}
.fk-icon{transition:transform .3s ease}
.fk-stat{font-family:Poppins;font-size:40px;font-weight:700;line-height:1.1;background:linear-gradient(135deg,#0270C9,#0289F7);-webkit-background-clip:text;background-clip:text;color:transparent}
@media (max-width:576px){.fk-stat{font-size:30px}}
/* Speakers. */
.fk-avatar{position:relative;display:flex;align-items:center;justify-content:center;width:142px;height:142px;padding:5px;box-sizing:border-box;border-radius:50%}
.fk-avatar::before{content:"";position:absolute;inset:0;border-radius:50%;background:conic-gradient(from 210deg,#0289F7,#111827,#0289F7)}
.fk-avatar img{position:relative;border:4px solid #ffffff;box-sizing:border-box;background:#ffffff}
.fk-speaker:hover .fk-avatar::before{animation:fk-ring 4s linear infinite}
@keyframes fk-ring{to{transform:rotate(360deg)}}
.fk-initials{isolation:isolate;font-family:Poppins;font-size:40px;font-weight:700;color:#0270C9}
.fk-initials::before{z-index:-2}
.fk-initials::after{content:"";position:absolute;inset:5px;border-radius:50%;background:#F3F8FE;border:4px solid #ffffff;z-index:-1}
.fk-company{display:inline-flex;padding:4px 12px;border-radius:999px;background:rgba(2,137,247,.1);color:#0270C9;font-size:13px;font-weight:700}
/* Partner logos. */
.fk-logo{display:flex!important;flex-direction:column;align-items:center;justify-content:center;gap:8px;width:220px;height:116px;padding:18px 22px;box-sizing:border-box;background:#ffffff;border:1px solid #E3E8EF;border-radius:18px;text-decoration:none;transition:transform .25s ease,box-shadow .25s ease,border-color .25s ease}
@media (max-width:576px){.fk-logo{width:calc(50% - 8px);height:96px;padding:14px}}
a.fk-logo:hover{transform:translateY(-3px);border-color:rgba(2,137,247,.3);box-shadow:0 16px 30px -18px rgba(17,24,39,.35)}
.fk-tier{font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#4B5563}
.fk-app-ico{width:48px;height:48px;margin:0;border-radius:12px}
.fk-tabs{display:inline-flex!important;align-self:flex-start;flex-wrap:wrap;gap:6px;padding:6px;border-radius:999px;background:#F3F8FE;border:1px solid #E3E8EF}
.fk-tab{display:inline-flex!important;align-items:center;gap:10px;padding:11px 20px;border:none;border-radius:999px;background:transparent;font:inherit;font-size:15px;font-weight:700;color:#111827;cursor:pointer;transition:background .2s ease,color .2s ease}
.fk-tab:hover{color:#0270C9}
.fk-tab.fk-on{background:#0270C9;color:#ffffff;box-shadow:0 10px 24px -12px rgba(2,112,201,.75)}
.fk-tab-count{display:inline-flex!important;align-items:center;justify-content:center;min-width:24px;height:22px;padding:0 7px;box-sizing:border-box;border-radius:999px;background:rgba(2,137,247,.12);color:#0270C9;font-size:12.5px}
.fk-tab.fk-on .fk-tab-count{background:rgba(255,255,255,.22);color:#ffffff}
.fk-filters{display:flex!important;flex-wrap:wrap;gap:8px}
.fk-filter{padding:8px 16px;border-radius:999px;border:1px solid #E3E8EF;background:#ffffff;font:inherit;font-size:14px;font-weight:600;color:#4B5563;cursor:pointer;white-space:nowrap;transition:background .2s ease,color .2s ease,border-color .2s ease}
.fk-filter:hover{border-color:#0270C9;color:#0270C9}
.fk-filter.fk-on{background:#111827;border-color:#111827;color:#ffffff}
.fk-tab:focus-visible,.fk-filter:focus-visible{outline:2px solid #0270C9;outline-offset:2px}
.fk-clamp{display:-webkit-box!important;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.fk-off{display:none!important}
@media (max-width:767px){.fk-tabs{align-self:stretch}.fk-tab{flex:1;justify-content:center;padding:10px 12px;font-size:14px}.fk-filters{flex-wrap:nowrap;overflow-x:auto;padding-bottom:4px;scrollbar-width:none}}
.fk-app{transition:border-color .2s ease,transform .25s ease,box-shadow .25s ease}
a.fk-app:hover{border-color:#0270C9;transform:translateY(-3px);box-shadow:0 18px 36px -22px rgba(17,24,39,.35)}
a.fk-app:hover .fk-app-more{text-decoration:underline}
.fk-app-group{font-family:Poppins;font-size:15px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#111827;padding-bottom:10px;border-bottom:1px solid #E3E8EF}
/* An event's page. */
.fk-details{box-shadow:0 30px 60px -40px rgba(17,24,39,.45)}
.fk-link{font-size:14.5px;font-weight:700;color:#0270C9;text-decoration:none}
.fk-link:hover{text-decoration:underline}
.fk-link::after{content:" ↗"}
.fk-cal{display:inline-flex;align-items:center;padding:8px 14px;border-radius:999px;background:#F3F8FE;border:1px solid rgba(2,137,247,.22);color:#111827;font-size:13.5px;font-weight:700;text-decoration:none;transition:background .2s ease}
.fk-cal:hover{background:rgba(2,137,247,.1)}
.fk-slot{border-bottom:1px solid #E3E8EF}
.fk-slot:first-child{border-top:1px solid #E3E8EF}
.fk-prose{font-size:17px;line-height:1.8;color:#4B5563}
.fk-prose .ql-editor{padding:0;white-space:normal}
.fk-prose p,.fk-prose ul,.fk-prose ol,.fk-prose blockquote{margin:0 0 1em}
.fk-prose h1,.fk-prose h2{font-family:Poppins;font-size:24px;line-height:1.3;font-weight:700;color:#111827;margin:1.4em 0 .5em}
.fk-prose h3,.fk-prose h4{font-family:Poppins;font-size:19px;line-height:1.35;font-weight:600;color:#111827;margin:1.3em 0 .4em}
.fk-prose a{color:#0270C9;font-weight:600;text-decoration:underline;text-underline-offset:3px}
.fk-prose ul,.fk-prose ol{padding-left:1.4em}
.fk-prose li{margin:.35em 0}
.fk-prose li[data-list=bullet]{list-style:disc}
.fk-prose strong{color:#111827}
.fk-prose img{max-width:100%;height:auto;border-radius:14px}
.fk-video{position:relative;width:100%;max-width:960px;align-self:center;aspect-ratio:16 / 9;border-radius:20px;overflow:hidden;background:#111827;box-shadow:0 30px 60px -34px rgba(17,24,39,.5)}
.fk-video iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.fk-crumbs a{text-decoration:none}
/* FAQs. */
.fk-faq{transition:border-color .2s ease,box-shadow .2s ease}
.fk-faq:hover,.fk-faq.fk-open{border-color:rgba(2,137,247,.3)!important;box-shadow:0 14px 30px -20px rgba(17,24,39,.35)}
.fk-faq h3{display:flex;gap:16px;align-items:center;justify-content:space-between;user-select:none}
.fk-faq h3:focus-visible{outline:2px solid #0270C9;outline-offset:-2px;border-radius:16px}
.fk-faq h3::after{content:"";flex:none;width:32px;height:32px;border-radius:50%;background:rgba(2,137,247,.12) no-repeat center/13px 13px """
	+ PLUS
	+ """;transition:transform .35s cubic-bezier(.2,.7,.2,1),background-color .25s ease}
.fk-faq.fk-open h3::after{transform:rotate(45deg);background-color:#0270C9;background-image:"""
	+ PLUS_WHITE
	+ """}
.fk-faq-a{display:grid;grid-template-rows:1fr}
.fk-js .fk-faq-a{grid-template-rows:0fr;transition:grid-template-rows .4s cubic-bezier(.2,.7,.2,1)}
.fk-js .fk-faq.fk-open .fk-faq-a{grid-template-rows:1fr}
/* Dark band at the end of a page. */
.fk-cta{position:relative;overflow:hidden;background:radial-gradient(600px 320px at 100% 0%,rgba(2,137,247,.45),transparent 60%),linear-gradient(120deg,#111827 0%,#111827 60%,#0270C9 140%)!important}
.fk-cta::before,.fk-cta::after{content:"";position:absolute;border-radius:50%;pointer-events:none;border:1px solid rgba(255,255,255,.12)}
.fk-cta::before{width:520px;height:520px;right:-140px;top:-260px;background:rgba(255,255,255,.04)}
.fk-cta::after{width:300px;height:300px;right:140px;bottom:-220px}
/* Footer. */
.fk-foot{position:relative;overflow:hidden}
.fk-foot::before{content:"";position:absolute;left:0;right:0;top:0;height:4px;background:linear-gradient(90deg,#0270C9,#0289F7,#0270C9)}
.fk-reach{display:flex!important;align-items:center;gap:10px;overflow-wrap:normal;word-break:normal}
.fk-foot{background:radial-gradient(700px 320px at 100% 0%,rgba(2,137,247,.22),transparent 65%),radial-gradient(500px 260px at 0% 100%,rgba(2,137,247,.1),transparent 60%),#111827!important}
.fk-foot .fk-soc{width:44px;height:44px;border-radius:12px;border:1px solid rgba(255,255,255,.08)}
.fk-foot .fk-soc::before{width:20px;height:20px}
.fk-soc-x,.fk-soc-github{border:1px solid rgba(255,255,255,.22)}
.fk-flink{transition:color .2s ease,transform .2s ease;display:inline-block;align-self:flex-start}
.fk-flink:hover{transform:translateX(3px)}
.fk-foot-btn{display:inline-flex!important;align-self:flex-start;align-items:center;margin-top:6px;padding:10px 18px;border-radius:999px;background:#0289F7;color:#ffffff!important;font-size:14.5px;font-weight:700;text-decoration:none;transition:transform .2s ease,box-shadow .2s ease}
.fk-foot-btn:hover{transform:translateY(-2px);box-shadow:0 12px 24px -12px rgba(2,137,247,.8)}
.fk-top{font-size:14px;font-weight:600;color:rgba(255,255,255,.75)!important;text-decoration:none}
.fk-news-input{flex:1;min-width:0;height:48px;padding:0 18px;border-radius:999px;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.08);color:#ffffff;font:inherit;font-size:15px;outline:none;transition:border-color .2s ease,background .2s ease}
.fk-news-input::placeholder{color:rgba(255,255,255,.45)}
.fk-news-input:focus{border-color:#0289F7;background:rgba(255,255,255,.12)}
.fk-news-btn{height:48px;padding:0 24px;border:0;border-radius:999px;background:#0289F7;color:#ffffff;font:inherit;font-size:15px;font-weight:700;cursor:pointer;white-space:nowrap;transition:transform .2s ease,box-shadow .2s ease,opacity .2s ease}
.fk-news-btn:hover{transform:translateY(-2px);box-shadow:0 12px 24px -12px rgba(2,137,247,.8)}
.fk-news-btn:disabled{opacity:.6;cursor:default;transform:none;box-shadow:none}
.fk-news-btn:focus-visible,.fk-news-input:focus-visible{outline:2px solid #ffffff;outline-offset:2px}
.fk-news-msg{min-height:1.2em;margin:0 0 0 18px;font-size:14px;line-height:1.5;color:rgba(255,255,255,.75)}
.fk-news-msg.fk-ok{color:#7CC4FF}
.fk-news-msg.fk-bad{color:#FFB4A9}
.fk-news.fk-done .fk-news-row{display:none}
.fk-top:hover{color:#ffffff!important}
.fk-reach::before{content:"";flex:none;width:16px;height:16px;background:#0289F7;"""
	+ MASK
	+ """}
.fk-soc{display:inline-flex!important;background:#0289F7;align-items:center;justify-content:center;width:38px;height:38px;border-radius:11px;transition:transform .2s ease,filter .2s ease}
.fk-soc:hover{transform:translateY(-3px);filter:brightness(1.12)}
.fk-soc::before{content:"";width:18px;height:18px;background:#ffffff;"""
	+ MASK
	+ """}
.fk-soc-sm{width:34px;height:34px;border-radius:10px}
.fk-soc-sm::before{width:16px;height:16px}
.fk-announce[hidden]{display:none!important}
/* Sections rise in as they scroll into view; cards follow one after another along each row. */
.fk-js .fk-reveal>div{opacity:0;transform:translateY(18px);transition:opacity .7s ease,transform .7s ease}
.fk-js .fk-reveal.fk-in>div{opacity:1;transform:none}
.fk-pre{opacity:0;transform:translateY(28px) scale(.97)}
.fk-rising{transition:opacity .8s cubic-bezier(.2,.7,.2,1),transform .8s cubic-bezier(.2,.7,.2,1)!important}
@media (prefers-reduced-motion: reduce){html{scroll-behavior:auto}.fk-js .fk-reveal>div,.fk-pre,.fk-hero *,.fk-spot,.fk-hero-img,.fk-event-cover{opacity:1!important;transform:none!important;transition:none!important;animation:none!important}.fk-card,.fk-btn{transition:none}}
"""
	+ ICON_CSS
	+ SOCIAL_CSS
	+ ".fk-soc.fk-i-link::before{-webkit-mask-image:"
	+ svg_mask(ICONS["link"])
	+ ";mask-image:"
	+ svg_mask(ICONS["link"])
	+ "}\n"
)

SITE_JS = """
(function () {
	// Wording comes from the page (window.fkText, from Community Details), so this file never changes with it.
	var T = window.fkText || {};
	// Highlight the menu item for the current section; event pages count under /events.
	var sections = window.fkNav || {};
	document.addEventListener("DOMContentLoaded", function () {
		var path = location.pathname.replace(/\\/+$/, "") || "/";
		document.querySelectorAll(".fk-nav > a, .fk-drop > a, .fk-menu-link").forEach(function (link) {
			var prefixes = sections[link.getAttribute("href")] || [];
			var on = prefixes.some(function (p) { return path === p || (p !== "/" && path.indexOf(p + "/") === 0); });
			link.classList.toggle("fk-active", on);
			if (on) link.setAttribute("aria-current", "page");
		});
	});
	// Products page: the tabs (Frappe apps, Custom Solutions) and each tab's category filters.
	// /products#apps and /products#community-apps, from the menu, open their tab.
	document.addEventListener("DOMContentLoaded", function () {
		var tabs = Array.prototype.slice.call(document.querySelectorAll(".fk-tab"));
		if (!tabs.length) return;
		var select = function (key, focus) {
			var tab = tabs.filter(function (t) { return t.getAttribute("data-fk-tab") === key; })[0];
			if (!tab) return false;
			tabs.forEach(function (t) {
				var on = t === tab;
				t.classList.toggle("fk-on", on);
				t.setAttribute("aria-selected", on ? "true" : "false");
				t.tabIndex = on ? 0 : -1;
			});
			document.querySelectorAll(".fk-tabpane").forEach(function (pane) {
				pane.classList.toggle("fk-off", pane.getAttribute("data-fk-pane") !== key);
			});
			if (focus) tab.focus();
			return true;
		};
		tabs.forEach(function (tab, index) {
			tab.tabIndex = tab.classList.contains("fk-on") ? 0 : -1;
			tab.addEventListener("click", function () {
				select(tab.getAttribute("data-fk-tab"));
				history.replaceState(null, "", "#" + tab.getAttribute("data-fk-tab"));
			});
			tab.addEventListener("keydown", function (event) {
				var step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
				if (!step) return;
				event.preventDefault();
				var next = tabs[(index + step + tabs.length) % tabs.length];
				select(next.getAttribute("data-fk-tab"), true);
			});
		});
		var fromAddress = function () {
			if (select(location.hash.slice(1))) tabs[0].closest("section").scrollIntoView();
		};
		fromAddress();
		window.addEventListener("hashchange", fromAddress);
		document.querySelectorAll(".fk-filter").forEach(function (button) {
			button.addEventListener("click", function () {
				var pane = button.closest(".fk-tabpane"), value = button.getAttribute("data-fk-filter");
				pane.querySelectorAll(".fk-filter").forEach(function (b) {
					b.classList.toggle("fk-on", b === button);
					b.setAttribute("aria-pressed", b === button ? "true" : "false");
				});
				pane.querySelectorAll("[data-fk-cat]").forEach(function (card) {
					card.classList.toggle("fk-off", value !== "*" && card.getAttribute("data-fk-cat") !== value);
				});
			});
		});
	});
	// Products panel: pointing at a button shows its apps; clicking it opens that part of the Products page.
	document.addEventListener("DOMContentLoaded", function () {
		document.querySelectorAll(".fk-mega-tab").forEach(function (tab) {
			var show = function () {
				var mega = tab.closest(".fk-mega");
				mega.querySelectorAll(".fk-mega-tab").forEach(function (t) { t.classList.toggle("fk-on", t === tab); });
				mega.querySelectorAll("[data-fk-pane]").forEach(function (pane) {
					pane.classList.toggle("fk-off", pane.getAttribute("data-fk-pane") !== tab.getAttribute("data-fk-tab"));
				});
			};
			tab.addEventListener("mouseenter", show);
			tab.addEventListener("focus", show);
		});
	});
	// Announcement bar: shown only between its Show From and Show Until days (the visitor's own date).
	document.addEventListener("DOMContentLoaded", function () {
		var bar = document.querySelector(".fk-announce");
		if (!bar) return;
		var now = new Date(), pad = function (n) { return (n < 10 ? "0" : "") + n; };
		var today = now.getFullYear() + "-" + pad(now.getMonth() + 1) + "-" + pad(now.getDate());
		var from = bar.getAttribute("data-from"), until = bar.getAttribute("data-until");
		if ((from && today < from) || (until && today > until)) bar.hidden = true;
	});
	// Share buttons: link to the address the visitor is on, and copy it on request.
	document.addEventListener("DOMContentLoaded", function () {
		var canonical = document.querySelector('link[rel="canonical"]');
		var url = encodeURIComponent(canonical ? canonical.href : location.href.split("#")[0]);
		var heading = document.querySelector("h1");
		var text = encodeURIComponent(heading ? heading.textContent.trim() : document.title);
		var links = { whatsapp: "https://wa.me/?text=" + text + "%20" + url, linkedin: "https://www.linkedin.com/sharing/share-offsite/?url=" + url, x: "https://x.com/intent/post?text=" + text + "&url=" + url };
		document.querySelectorAll("a[data-share]").forEach(function (link) {
			var href = links[link.getAttribute("data-share")];
			if (href) link.href = href;
		});
	});
	document.addEventListener("click", function (event) {
		var button = event.target.closest && event.target.closest(".fk-share-copy");
		if (!button) return;
		var status = button.parentElement.querySelector(".fk-share-status");
		var canonical = document.querySelector('link[rel="canonical"]');
		var url = canonical ? canonical.href : location.href.split("#")[0];
		function done() { if (status) { status.textContent = T.shareCopied || ""; setTimeout(function () { status.textContent = ""; }, 3000); } }
		if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(url).then(done, function () { window.prompt("", url); });
		else window.prompt("", url);
	});
	// FAQs: a question opens to show its answer; clicking it again closes it.
	function toggleFaq(question) {
		var item = question.closest(".fk-faq"), open = !item.classList.contains("fk-open");
		item.classList.toggle("fk-open", open);
		question.setAttribute("aria-expanded", open ? "true" : "false");
	}
	document.addEventListener("click", function (event) {
		var question = event.target.closest && event.target.closest(".fk-faq h3");
		if (question) toggleFaq(question);
	});
	document.addEventListener("keydown", function (event) {
		var question = event.target.closest && event.target.closest(".fk-faq h3");
		if (question && (event.key === "Enter" || event.key === " ")) { event.preventDefault(); toggleFaq(question); }
	});
	if (!("IntersectionObserver" in window)) return;
	document.documentElement.classList.add("fk-js");
	// The footer sign-up: send the address, then say to check the inbox (the email has a confirm link).
	// Pages are cached for everyone, so a signed-in visitor's CSRF token is fetched first; guests need none.
	function csrfToken() {
		var token = window.frappe && frappe.csrf_token;
		if (token && token !== "None") return Promise.resolve(token);
		return fetch("/api/method/frappe_kenya.api.csrf_token", { credentials: "same-origin" })
			.then(function (r) { return r.ok ? r.json() : {}; })
			.then(function (r) { return r.message || ""; })
			.catch(function () { return ""; });
	}
	document.addEventListener("submit", function (event) {
		var form = event.target.closest && event.target.closest("form.fk-news");
		if (!form) return;
		event.preventDefault();
		var input = form.querySelector("input[type=email]"), button = form.querySelector("button"), msg = form.querySelector(".fk-news-msg");
		var say = function (text, cls) { msg.textContent = text; msg.className = "fk-news-msg" + (cls ? " " + cls : ""); };
		if (!input.value.trim() || !input.checkValidity()) { say(form.dataset.error, "fk-bad"); input.focus(); return; }
		button.disabled = true;
		say(form.dataset.sending);
		csrfToken().then(function (token) {
			return fetch("/api/method/frappe_kenya.api.subscribe", {
				method: "POST",
				credentials: "same-origin",
				headers: { "Content-Type": "application/json", Accept: "application/json", "X-Frappe-CSRF-Token": token },
				body: JSON.stringify({ email: input.value.trim() }),
			});
		}).then(function (r) {
			if (!r.ok) throw new Error(r.status);
			form.classList.add("fk-done");
			say(form.dataset.thanks, "fk-ok");
		}).catch(function () {
			say(form.dataset.error, "fk-bad");
		}).then(function () { button.disabled = false; });
	});
	document.addEventListener("DOMContentLoaded", function () {
		var observer = new IntersectionObserver(function (entries) {
			entries.forEach(function (entry) {
				if (entry.isIntersecting) { entry.target.classList.add("fk-in"); observer.unobserve(entry.target); }
			});
		}, { rootMargin: "0px 0px -60px 0px" });
		document.querySelectorAll(".fk-reveal").forEach(function (el) { observer.observe(el); });
		if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
		// Cards rise in one by one: each waits a little longer than the one to its left.
		var rise = new IntersectionObserver(function (entries) {
			entries.forEach(function (entry) {
				if (!entry.isIntersecting) return;
				var el = entry.target, top = el.offsetTop, column = 0;
				Array.prototype.forEach.call(el.parentElement.children, function (sibling) {
					if (sibling !== el && sibling.offsetTop === top && sibling.offsetLeft < el.offsetLeft) column++;
				});
				var delay = Math.min(column, 5) * 110;
				el.style.transitionDelay = delay + "ms";
				el.classList.remove("fk-pre");
				rise.unobserve(el);
				setTimeout(function () { el.classList.remove("fk-rising"); el.style.transitionDelay = ""; }, delay + 1400);
			});
		}, { rootMargin: "0px 0px -40px 0px" });
		document.querySelectorAll(".fk-card:not(.fk-details), .fk-faq, .fk-logo").forEach(function (el) {
			el.classList.add("fk-pre", "fk-rising");
			rise.observe(el);
		});
	});
})();
"""
