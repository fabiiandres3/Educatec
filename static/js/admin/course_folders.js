(() => {
    "use strict";

    const transformFromRect = (from, to) => {
        const dx = from.left + from.width / 2 - (to.left + to.width / 2);
        const dy = from.top + from.height / 2 - (to.top + to.height / 2);
        const sx = from.width / to.width;
        const sy = from.height / to.height;
        return `translate(${dx}px, ${dy}px) scale(${sx}, ${sy})`;
    };

    const closeFolder = (folder, animate = true) => {
        if (!folder) return;
        if (folder._folderClosing) return;
        const placeholder = folder._folderPlaceholder;
        const layer = folder._folderLayer;
        let closeAnimation = null;
        const restore = () => {
            closeAnimation?.cancel();
            closeAnimation = null;
            folder._folderOpenAnimation?.cancel();
            folder._folderOpenAnimation = null;
            folder._folderClosing = false;
            folder.classList.remove("folder-details-open");
            folder.removeAttribute("role");
            folder.removeAttribute("aria-modal");
            folder.removeAttribute("aria-labelledby");
            const button = folder.querySelector("[data-folder-toggle]");
            if (button) {
                button.setAttribute("aria-expanded", "false");
                button.setAttribute("aria-label", `Ver información de ${folder.dataset.folderTitle || "la carpeta"}`);
                button.title = "Ver información";
            }
            if (placeholder?.isConnected) {
                placeholder.replaceWith(folder);
                placeholder.remove();
            }
            layer?.remove();
            folder._folderPlaceholder = null;
            folder._folderLayer = null;
        };

        if (!animate || !placeholder?.isConnected || !layer) {
            restore();
            return;
        }
        folder._folderClosing = true;
        const from = folder.getBoundingClientRect();
        folder._folderOpenAnimation?.cancel();
        folder._folderOpenAnimation = null;
        const popup = folder.getBoundingClientRect();
        const to = placeholder.getBoundingClientRect();
        const duration = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 300;
        if (!duration || !folder.animate) {
            restore();
            return;
        }
        closeAnimation = folder.animate(
            [
                { transform: transformFromRect(from, popup), opacity: 1 },
                { transform: transformFromRect(to, popup), opacity: 0.88 },
            ],
            { duration, easing: "cubic-bezier(.4, 0, .8, .3)", fill: "forwards" },
        );
        closeAnimation.finished.then(restore, restore);
    };

    const openFolder = (folder) => {
        document.querySelectorAll(".educatec-folder.folder-details-open").forEach((open) => closeFolder(open, false));
        const rect = folder.getBoundingClientRect();
        const placeholder = document.createElement("div");
        placeholder.className = "folder-popup-placeholder";
        placeholder.setAttribute("aria-hidden", "true");
        placeholder.style.width = `${rect.width}px`;
        placeholder.style.height = `${rect.height}px`;
        folder.replaceWith(placeholder);

        const layer = document.createElement("div");
        layer.className = "page-body folder-popup-layer";
        layer.setAttribute("aria-hidden", "false");
        document.body.append(layer);
        layer.append(folder);
        folder._folderPlaceholder = placeholder;
        folder._folderLayer = layer;
        folder.classList.add("folder-details-open");
        folder.setAttribute("role", "dialog");
        folder.setAttribute("aria-modal", "true");
        const title = folder.querySelector(".folder-title");
        if (title) {
            if (!title.id) title.id = `folder-dialog-title-${Math.random().toString(36).slice(2, 10)}`;
            folder.setAttribute("aria-labelledby", title.id);
        }
        const button = folder.querySelector("[data-folder-toggle]");
        if (button) {
            button.setAttribute("aria-expanded", "true");
            button.setAttribute("aria-label", "Cerrar información");
            button.title = "Cerrar información";
            button.focus({ preventScroll: true });
        }
        if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches && folder.animate) {
            const expandedRect = folder.getBoundingClientRect();
            const openAnimation = folder.animate(
                [
                    { transform: transformFromRect(rect, expandedRect), opacity: 1 },
                    { transform: "translate(0, 0) scale(1)", opacity: 1 },
                ],
                { duration: 360, easing: "cubic-bezier(.2,.8,.2,1)", fill: "both" },
            );
            folder._folderOpenAnimation = openAnimation;
            openAnimation.finished.then(
                () => {
                    if (folder._folderOpenAnimation === openAnimation) {
                        openAnimation.cancel();
                        folder._folderOpenAnimation = null;
                    }
                },
                () => {},
            );
        }
    };

    document.querySelectorAll(".educatec-folder").forEach((folder) => {
        folder.dataset.folderTitle = folder.querySelector(".folder-title")?.textContent.trim() || "la carpeta";
        folder.addEventListener("click", (event) => {
            if (event.target.closest("a, .folder-action.delete")) return;
            if (folder.classList.contains("folder-details-open") && event.target.closest("[data-folder-toggle]")) {
                closeFolder(folder);
                return;
            }
            if (!folder.classList.contains("folder-details-open")) openFolder(folder);
        });
    });

    document.addEventListener("keydown", (event) => {
        if (event.key !== "Escape") return;
        closeFolder(document.querySelector(".educatec-folder.folder-details-open"));
    });

    document.addEventListener("click", (event) => {
        const openFolderElement = document.querySelector(".educatec-folder.folder-details-open");
        if (openFolderElement && !openFolderElement.contains(event.target)) closeFolder(openFolderElement);
    });
})();
