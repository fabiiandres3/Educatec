(() => {
    "use strict";

    const initializedCollections = new WeakSet();

    const read = (key) => {
        try {
            const raw = localStorage.getItem(key);
            if (!raw) return null;
            try {
                const value = JSON.parse(raw);
                if (value.mode === "grid" || value.mode === "list") return value.mode;
            } catch (_) { /* migrate the original plain-text preference */ }
            return raw === "grid" || raw === "list" ? raw : null;
        } catch (_) {
            return null;
        }
    };

    const write = (key, mode) => {
        try { localStorage.setItem(key, mode); } catch (_) { /* storage may be disabled */ }
    };

    function addItems(collection) {
        if (collection.dataset.viewLayout === "table") {
            collection.querySelectorAll("tbody tr").forEach((item) => item.setAttribute("data-view-item", ""));
        }
        const selector = collection.dataset.viewItemSelector;
        if (!selector) return;
        collection.querySelectorAll(selector).forEach((item) => item.setAttribute("data-view-item", ""));
    }

    function labelTableCells(collection) {
        const table = collection.matches("table") ? collection : collection.querySelector("table");
        if (!table) return;
        const labels = Array.from(table.querySelectorAll("thead tr:last-child th"), (th) => th.textContent.trim());
        table.querySelectorAll("tbody tr[data-view-item]").forEach((row) => {
            Array.from(row.cells).forEach((cell, index) => {
                if (!cell.hasAttribute("data-view-label") && labels[index]) cell.setAttribute("data-view-label", labels[index]);
            });
        });
    }

    function switchMarkup() {
        return `<div class="educatec-view-switch" role="group" aria-label="Cambiar presentación">
            <button type="button" data-view-choice="grid" aria-label="Vista de cuadrícula" title="Vista de cuadrícula">
                <svg viewBox="0 0 20 20" aria-hidden="true"><rect x="2.5" y="2.5" width="6" height="6" rx="1"/><rect x="11.5" y="2.5" width="6" height="6" rx="1"/><rect x="2.5" y="11.5" width="6" height="6" rx="1"/><rect x="11.5" y="11.5" width="6" height="6" rx="1"/></svg>
            </button>
            <button type="button" data-view-choice="list" aria-label="Vista de lista" title="Vista de lista">
                <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="3.5" cy="4" r="1"/><circle cx="3.5" cy="10" r="1"/><circle cx="3.5" cy="16" r="1"/><path d="M7 4h10M7 10h10M7 16h10"/></svg>
            </button>
        </div>`;
    }

    function controlHost(collection) {
        const explicit = collection.dataset.viewToolbar && document.querySelector(collection.dataset.viewToolbar);
        if (explicit) return explicit;
        if (collection.previousElementSibling?.matches("[data-view-toolbar]")) return collection.previousElementSibling;
        return collection.parentElement?.querySelector(":scope > [data-view-toolbar]") || null;
    }

    function initCollection(collection) {
        if (initializedCollections.has(collection)) return;
        initializedCollections.add(collection);
        addItems(collection);
        if (collection.dataset.viewLayout === "table") labelTableCells(collection);
        const key = collection.dataset.viewKey || `educatec-view:${location.pathname}:${collection.id || collection.dataset.viewLayout || "collection"}`;
        let controls = controlHost(collection)?.querySelector(".educatec-view-switch");
        if (!controls) {
            if (controlHost(collection)) {
                controlHost(collection).insertAdjacentHTML("beforeend", switchMarkup());
                controls = controlHost(collection).querySelector(".educatec-view-switch:last-child");
            } else {
                collection.insertAdjacentHTML("beforebegin", switchMarkup());
                controls = collection.previousElementSibling;
            }
        }

        const apply = (mode) => {
            collection.dataset.viewMode = mode;
            controls.querySelectorAll("[data-view-choice]").forEach((button) => {
                button.setAttribute("aria-pressed", String(button.dataset.viewChoice === mode));
            });
        };

        const choice = read(key) || collection.dataset.viewDefault || (collection.dataset.viewLayout === "cards" ? "grid" : "list");
        apply(choice);
        controls.querySelectorAll("[data-view-choice]").forEach((button) => {
            button.addEventListener("click", () => {
                const mode = button.dataset.viewChoice;
                write(key, mode);
                apply(mode);
            });
        });
    }

    function init() {
        document.querySelectorAll("[data-view-collection]").forEach((collection) => {
            initCollection(collection);
        });
        const collectionObserver = new MutationObserver((mutations) => {
            mutations.forEach(({ addedNodes }) => addedNodes.forEach((node) => {
                if (!(node instanceof Element)) return;
                if (node.matches("[data-view-collection]")) initCollection(node);
                node.querySelectorAll("[data-view-collection]").forEach(initCollection);
                const collection = node.closest("[data-view-collection]");
                if (collection) {
                    addItems(collection);
                    if (collection.dataset.viewLayout === "table") labelTableCells(collection);
                }
            }));
        });
        collectionObserver.observe(document.body, { childList: true, subtree: true });
    }

    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init, { once: true });
    else init();
})();
