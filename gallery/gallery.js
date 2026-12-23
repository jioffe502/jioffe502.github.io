const wall = document.querySelector(".gallery-wall");
const desktopPointer = matchMedia("(hover: hover) and (pointer: fine)");

wall.addEventListener("wheel", event => {
    if (!desktopPointer.matches || !event.cancelable || event.ctrlKey || event.shiftKey ||
        Math.abs(event.deltaX) >= Math.abs(event.deltaY)) return;

    const limit = wall.scrollWidth - wall.clientWidth;
    const step = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? wall.clientWidth : 1;
    const left = Math.max(0, Math.min(limit, wall.scrollLeft + event.deltaY * step));
    if (left === wall.scrollLeft) return;
    event.preventDefault();
    wall.scrollLeft = left;
}, { passive: false });

function enhanceGallery(gallery, dialog) {
    const links = [...gallery.querySelectorAll("a[data-photo]")];
    const indices = new Map(links.map((link, index) => [link.dataset.photo, index]));
    const picture = dialog.querySelector(".lightbox-image");
    const stage = dialog.querySelector(".lightbox-stage");
    const status = dialog.querySelector(".lightbox-status");
    const close = dialog.querySelector(".lightbox-close");
    const shift = (index, direction) => (index + direction + links.length) % links.length;
    let active = -1;
    let opener;
    let closing = false;
    let touchStart;
    let swiped = false;

    function showPhoto(index) {
        active = index;
        const thumb = links[index].querySelector("img");
        picture.width = Number(thumb.getAttribute("width"));
        picture.height = Number(thumb.getAttribute("height"));
        picture.style.setProperty("--photo-ratio", picture.width / picture.height);
        picture.alt = thumb.alt;
        picture.src = thumb.currentSrc || thumb.src;
        status.textContent = `Photo ${index + 1} of ${links.length}: ${thumb.alt}`;
        if (!dialog.open) dialog.showModal();

        const full = new Image();
        full.fetchPriority = "high";
        full.src = links[index].href;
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
    dialog.addEventListener("click", event => {
        if (!swiped && (event.target === dialog || event.target === stage)) dismiss();
    });
    dialog.addEventListener("cancel", event => {
        event.preventDefault();
        dismiss();
    });
    dialog.addEventListener("keydown", event => {
        if (!event.altKey && !event.ctrlKey && !event.metaKey &&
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
