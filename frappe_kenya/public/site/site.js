(function () {
	// Wording comes from the page (window.fkText, from Community Details), so this file never changes with it.
	var T = window.fkText || {};
	// Highlight the menu item for the current section; event pages count under /events.
	var sections = window.fkNav || {};
	document.addEventListener("DOMContentLoaded", function () {
		var path = location.pathname.replace(/\/+$/, "") || "/";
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
