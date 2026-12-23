function enhanceGallery(gallery, dialog) {
    const links = [...gallery.querySelectorAll("a[data-photo]")];
    if (!links.length) return;
    const indices = new Map(links.map((link, index) => [link.dataset.photo, index]));
    const picture = dialog.querySelector(".lightbox-image");
    const stage = dialog.querySelector(".lightbox-stage");
    const status = dialog.querySelector(".lightbox-status");
    const [close, prev, next] = dialog.querySelectorAll(".lightbox-button");
    const shift = (index, direction) => (index + direction + links.length) % links.length;
    let active = -1;
    let opener;
    let preloaded = new Map();
    let closing = false;
    let touchStart;
    let swiped = false;
    const isBackdrop = target => target === dialog || target === stage;

    function loadPhoto(index, priority) {
        const pending = preloaded.get(index);
        if (pending) {
            if (priority === "high") pending.fetchPriority = priority;
            return pending;
        }
        const image = new Image();
        image.fetchPriority = priority;
        image.src = links[index].href;
        return image;
    }

    function showPhoto(index) {
        active = index;
        const link = links[index];
        const thumb = link.querySelector("img");
        const caption = link.parentElement.querySelector(".work-caption")?.textContent;
        picture.width = Number(thumb.getAttribute("width"));
        picture.height = Number(thumb.getAttribute("height"));
        picture.style.setProperty("--photo-ratio", picture.width / picture.height);
        picture.alt = thumb.alt;
        picture.src = thumb.currentSrc || thumb.src;
        const catalog = `${String(index + 1).padStart(2, "0")} / ${links.length}`;
        status.textContent = caption ? `${catalog} · ${caption}` : catalog;
        if (!dialog.open) dialog.showModal();

        const full = loadPhoto(index, "high");
        const neighbors = new Set([shift(index, -1), shift(index, 1)]);
        neighbors.delete(index);
        preloaded = new Map([...neighbors].map(neighbor => [neighbor, loadPhoto(neighbor, "low")]));
        full.decode().then(() => {
            if (dialog.open && active === index) picture.src = full.src;
        }).catch(() => {});
    }

    function sync() {
        const index = indices.get(location.hash.slice(1)) ?? -1;
        if (index === active) return;
        if (index === -1) {
            const restoreFocus = opener || links[active];
            if (dialog.open) dialog.close();
            picture.removeAttribute("src");
            preloaded.clear();
            active = -1;
            restoreFocus?.focus({ preventScroll: Boolean(opener) });
            opener = null;
        } else {
            showPhoto(index);
        }
    }

    function move(direction) {
        if (closing || active < 0) return;
        const link = links[shift(active, direction)];
        history.replaceState(history.state, "", "#" + link.dataset.photo);
        sync();
    }

    function dismiss() {
        if (closing) return;
        if (history.state?.galleryViewer) {
            closing = true;
            history.back();
        } else {
            history.replaceState(history.state, "", location.pathname + location.search);
            sync();
        }
    }

    for (const link of links) link.setAttribute("aria-haspopup", "dialog");
    gallery.addEventListener("click", event => {
        const link = event.target.closest("a[data-photo]");
        if (!link || event.defaultPrevented || event.button !== 0 ||
            event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        if (active !== -1) return;
        opener = link;
        history.pushState({ ...history.state, galleryViewer: true }, "", "#" + link.dataset.photo);
        sync();
    });

    close.addEventListener("click", dismiss);
    prev.addEventListener("click", () => move(-1));
    next.addEventListener("click", () => move(1));
    dialog.addEventListener("click", event => {
        if (!swiped && isBackdrop(event.target)) dismiss();
    });
    dialog.addEventListener("cancel", event => {
        event.preventDefault();
        dismiss();
    });
    dialog.addEventListener("keydown", event => {
        if (event.key === "Tab") {
            if (event.shiftKey && document.activeElement === close) {
                event.preventDefault();
                next.focus();
            } else if (!event.shiftKey && document.activeElement === next) {
                event.preventDefault();
                close.focus();
            }
        } else if (!event.altKey && !event.ctrlKey && !event.metaKey &&
                   (event.key === "ArrowLeft" || event.key === "ArrowRight")) {
            event.preventDefault();
            move(event.key === "ArrowLeft" ? -1 : 1);
        }
    });

    dialog.addEventListener("pointerdown", event => {
        swiped = false;
        if (event.pointerType === "touch" && event.isPrimary) {
            touchStart = { x: event.clientX, y: event.clientY, target: event.target };
        }
    });
    dialog.addEventListener("pointercancel", () => { touchStart = null; });
    dialog.addEventListener("pointerup", event => {
        if (!touchStart || event.pointerType !== "touch" || !event.isPrimary) return;
        const { x, y, target } = touchStart;
        const dx = event.clientX - x;
        const dy = event.clientY - y;
        touchStart = null;
        if (stage.contains(target) && Math.abs(dx) >= 48 && Math.abs(dx) > Math.abs(dy)) {
            swiped = true;
            move(dx < 0 ? 1 : -1);
        } else if (isBackdrop(target) && Math.hypot(dx, dy) < 10) {
            dismiss();
        }
    });

    function syncHistory() {
        closing = false;
        sync();
    }

    window.addEventListener("popstate", syncHistory);
    window.addEventListener("hashchange", syncHistory);
    sync();
}

function trackRamp(map) {
    const links = [...map.querySelectorAll("a")];
    const bays = links.map(link => document.getElementById(link.hash.slice(1)));
    const wide = window.matchMedia("(min-width: 1024px)");
    let active;
    let queued = false;

    function update() {
        queued = false;
        if (!wide.matches) return;
        const marker = window.innerHeight * .4;
        let current = links[0];
        for (const [index, bay] of bays.entries()) {
            if (bay.getBoundingClientRect().top > marker) break;
            current = links[index];
        }
        if (current === active) return;
        active?.removeAttribute("aria-current");
        current.setAttribute("aria-current", "location");
        active = current;
    }

    function schedule() {
        if (queued || !wide.matches) return;
        queued = true;
        requestAnimationFrame(update);
    }

    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    window.addEventListener("pageshow", schedule);
    update();
}

const gallery = document.querySelector(".gallery");
const dialog = document.querySelector(".lightbox");
const map = gallery?.querySelector(".ramp-map");
if (gallery && typeof dialog?.showModal === "function") enhanceGallery(gallery, dialog);
if (map) trackRamp(map);
