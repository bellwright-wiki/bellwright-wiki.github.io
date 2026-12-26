
(() => {
    "use strict";

    const SELECTORS = {
        markdownBody: ".markdown-body",
        table: "table",
        logo: ".logo",
    };

    function trackAnalyticsEvent(name, parameters) {
        if (typeof window.gtag === "function") {
            window.gtag("event", name, parameters);
        }
    }

    // Table sorting

    function compareCells(left, right, ascending) {
        const x = left.trim();
        const y = right.trim();
        const nx = Number(x);
        const ny = Number(y);

        if (
            x !== "" &&
            y !== "" &&
            !Number.isNaN(nx) &&
            !Number.isNaN(ny)
        ) {
            return ascending ? nx - ny : ny - nx;
        }

        return ascending
            ? x.localeCompare(y)
            : y.localeCompare(x);
    }

    function sortTable(table, header, column) {
        const tbody = table.querySelector("tbody");
        if (!tbody) return;

        const headers = table.querySelectorAll("thead th");
        const ascending = header.dataset.order !== "asc";
        const rows = [...tbody.rows];

        rows.sort((left, right) => {
            const x = left.cells[column]?.textContent ?? "";
            const y = right.cells[column]?.textContent ?? "";
            return compareCells(x, y, ascending);
        });

        rows.forEach((row) => tbody.appendChild(row));

        headers.forEach((cell) => {
            delete cell.dataset.order;
            cell.removeAttribute("aria-sort");
        });

        header.dataset.order = ascending ? "asc" : "desc";
        header.setAttribute("aria-sort", ascending ? "ascending" : "descending");
    }

    function initializeTableSorting() {
        document.querySelectorAll(SELECTORS.table).forEach((table) => {
            const headers = table.querySelectorAll("thead th");
            if (!headers.length || !table.querySelector("tbody")) return;

            headers.forEach((header, column) => {
                header.classList.add("sortable");
                header.tabIndex = header.tabIndex < 0 ? 0 : header.tabIndex;

                header.addEventListener("click", () => {
                    sortTable(table, header, column);
                });

                header.addEventListener("keydown", (event) => {
                    if (event.key !== "Enter" && event.key !== " ") return;

                    event.preventDefault();
                    sortTable(table, header, column);
                });
            });
        });
    }

    // Logo animation

    function initializeLogo() {
        document.querySelector(SELECTORS.logo)?.addEventListener("click", (event) => {
            const logo = event.currentTarget;
            logo.classList.remove("ringing");
            void logo.offsetWidth;
            logo.classList.add("ringing");
        });
    }

    // Pagefind search and navigation analytics

    function createSearchElement() {
        const container = document.createElement("div");
        const icon = document.createElement("span");
        const input = document.createElement("input");
        const results = document.createElement("div");

        container.className = "site-search";
        container.dataset.pagefindIgnore = "";

        icon.className = "site-search-icon";
        icon.setAttribute("aria-hidden", "true");

        input.id = "search-input";
        input.className = "form-control input-block";
        input.type = "search";
        input.placeholder = "Search Wiki";
        input.autocomplete = "off";
        input.setAttribute("aria-label", "Search Wiki");

        results.id = "search-results";
        results.setAttribute("aria-live", "polite");
        results.dataset.pagefindIgnore = "";

        container.append(icon, input);

        return { container, input, results };
    }

    function initializeSearch(markdownBody) {
        const firstHeading = markdownBody.querySelector("h1");
        const scriptUrl = document.currentScript?.src;

        if (!firstHeading || !scriptUrl) return;

        const { container, input, results } = createSearchElement();
        firstHeading.after(container, results);

        let pagefindPromise;
        let searchRequest = 0;

        function loadPagefind() {
            pagefindPromise ??= import(
                new URL("../pagefind/pagefind.js", scriptUrl)
            ).then(async (module) => {
                const siteRoot = new URL("../", scriptUrl);
                await module.options({ baseUrl: siteRoot.pathname });
                return module;
            });

            return pagefindPromise;
        }

        function renderResults(items) {
            results.replaceChildren();

            if (!items.length) {
                results.textContent = "No results found.";
                return;
            }

            items.forEach((item) => {
                const article = document.createElement("article");
                const heading = document.createElement("h2");
                const link = document.createElement("a");
                const excerpt = document.createElement("p");

                article.className = "search-result";
                link.href = item.url;
                link.textContent = item.meta.title;
                excerpt.innerHTML = item.excerpt;

                heading.append(link);
                article.append(heading, excerpt);
                results.append(article);
            });
        }

        input.addEventListener("input", async () => {
            const query = input.value.trim();
            const request = ++searchRequest;

            if (!query) {
                results.replaceChildren();
                return;
            }

            const pagefind = await loadPagefind();
            if (request !== searchRequest) return;

            const search = await pagefind.debouncedSearch(query);
            if (request !== searchRequest || search === null) return;

            const items = await Promise.all(
                search.results.slice(0, 20).map((result) => result.data())
            );

            if (request !== searchRequest) return;

            trackAnalyticsEvent("search", { search_term: query });
            renderResults(items);
        });

        markdownBody.addEventListener("click", (event) => {
            if (!(event.target instanceof Element)) return;

            const link = event.target.closest("a[href]");
            if (!link || link.hasAttribute("download")) return;

            const destination = new URL(link.href, window.location.href);

            if (destination.origin !== window.location.origin) return;
            if (destination.pathname === window.location.pathname) return;

            trackAnalyticsEvent("select_content", {
                content_type: "wiki_entity",
                content_id: destination.pathname,
                link_text: link.textContent.trim(),
                link_url: destination.href,
            });
        });
    }

    initializeTableSorting();
    initializeLogo();

    const markdownBody = document.querySelector(SELECTORS.markdownBody);
    if (markdownBody) {
        initializeSearch(markdownBody);
    }
})();
