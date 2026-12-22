function enhanceGallery(gallery, dialog) {
    const links = [...gallery.querySelectorAll("a[data-photo]")];
    const indices = new Map(links.map((link, index) => [link.dataset.photo, index]));
    const picture = dialog.querySelector(".lightbox-image");
    const stage = dialog.querySelector(".lightbox-stage");
    const count = dialog.querySelector(".lightbox-count");
    const [close, prev, next] = dialog.querySelectorAll(".lightbox-button");
    const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
    const shift = (index, direction) => (index + direction + links.length) % links.length;
    let active = -1;
    let requested = -1;
    let opener;
    let preloaded = new Map();
    let animating;
    let closing = false;
    let touchStart;
    let swiped = false;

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
        const thumb = links[index].querySelector("img");
        picture.width = Number(thumb.getAttribute("width"));
        picture.height = Number(thumb.getAttribute("height"));
        picture.style.setProperty("--photo-ratio", picture.width / picture.height);
        picture.alt = thumb.alt;
        picture.src = thumb.currentSrc || thumb.src;
        count.textContent = `${index + 1} / ${links.length}`;
        if (!dialog.open) dialog.showModal();

        const full = loadPhoto(index, "high");
        const neighbors = new Set([shift(index, -1), shift(index, 1)]);
        neighbors.delete(index);
        preloaded = new Map([...neighbors].map(neighbor => [neighbor, loadPhoto(neighbor, "low")]));
        const transition = animating;
        full.decode().then(async () => {
            if (transition) await transition.finished;
            if (dialog.open && active === index) picture.src = full.src;
        }).catch(() => {});
    }

    function sync(animate = false) {
        const index = indices.get(location.hash.slice(1)) ?? -1;
        if (index === requested) return;
        requested = index;
        animating?.skipTransition();
        if (index === -1) {
            const restoreFocus = opener || links[active];
            if (dialog.open) dialog.close();
            picture.removeAttribute("src");
            preloaded.clear();
            active = -1;
            restoreFocus?.focus({ preventScroll: Boolean(opener) });
            opener = null;
        } else if (animate && !dialog.open && document.startViewTransition && !reducedMotion.matches) {
            const thumb = links[index].querySelector("img");
            thumb.style.viewTransitionName = "gallery-photo";
            const transition = document.startViewTransition(() => {
                thumb.style.viewTransitionName = "";
                if (requested !== index) return;
                picture.style.viewTransitionName = "gallery-photo";
                showPhoto(index);
            });
            animating = transition;
            transition.ready.catch(() => {});
            transition.finished.finally(() => {
                if (animating === transition) {
                    picture.style.viewTransitionName = "";
                    animating = null;
                }
            });
        } else {
            picture.style.viewTransitionName = "";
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
        if (requested !== -1) return;
        opener = link;
        history.pushState({ ...history.state, galleryViewer: true }, "", "#" + link.dataset.photo);
        sync(true);
    });

    close.addEventListener("click", dismiss);
    prev.addEventListener("click", () => move(-1));
    next.addEventListener("click", () => move(1));
    dialog.addEventListener("click", event => {
        if (!swiped && (event.target === dialog || event.target === stage)) dismiss();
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

    dialog.addEventListener("pointerdown", () => { swiped = false; });
    stage.addEventListener("pointerdown", event => {
        if (event.pointerType === "touch" && event.isPrimary) {
            touchStart = { x: event.clientX, y: event.clientY };
        }
    });
    stage.addEventListener("pointercancel", () => { touchStart = null; });
    stage.addEventListener("pointerup", event => {
        if (!touchStart || event.pointerType !== "touch" || !event.isPrimary) return;
        const dx = event.clientX - touchStart.x;
        const dy = event.clientY - touchStart.y;
        touchStart = null;
        if (Math.abs(dx) >= 48 && Math.abs(dx) > Math.abs(dy)) {
            swiped = true;
            move(dx < 0 ? 1 : -1);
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

const gallery = document.querySelector(".gallery");
const dialog = document.querySelector(".lightbox");
if (typeof dialog.showModal === "function") enhanceGallery(gallery, dialog);
