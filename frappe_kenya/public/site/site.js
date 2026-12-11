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
