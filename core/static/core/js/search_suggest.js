document.addEventListener("DOMContentLoaded", () => {
    const form = document.querySelector(".header-search");
    if (!form) {
        return;
    }

    const input = form.querySelector('input[name="q"]');
    const box = form.querySelector("[data-search-suggestions]");
    const suggestUrl = form.dataset.suggestUrl;
    if (!input || !box || !suggestUrl) {
        return;
    }

    let timerId = null;
    let activeController = null;

    function hideBox() {
        box.classList.add("d-none");
        box.innerHTML = "";
    }

    function renderSuggestions(items) {
        box.innerHTML = "";
        if (!items || items.length === 0) {
            hideBox();
            return;
        }

        for (const item of items) {
            const link = document.createElement("a");
            link.href = item.url;
            link.className =
                "list-group-item list-group-item-action d-flex justify-content-between align-items-center";

            const titleSpan = document.createElement("span");
            titleSpan.className = "text-truncate me-2";
            titleSpan.textContent = item.title;

            const ratingBadge = document.createElement("span");
            ratingBadge.className = "badge text-bg-secondary rounded-pill";
            ratingBadge.textContent = item.rating ?? 0;

            link.append(titleSpan, ratingBadge);
            box.appendChild(link);
        }

        box.classList.remove("d-none");
    }

    async function fetchSuggestions(query) {
        if (activeController) {
            activeController.abort();
        }
        activeController = new AbortController();

        const url = `${suggestUrl}?q=${encodeURIComponent(query)}`;
        const response = await fetch(url, {
            headers: { "X-Requested-With": "XMLHttpRequest" },
            signal: activeController.signal,
        });
        if (!response.ok) {
            throw new Error(`Suggest request failed: ${response.status}`);
        }
        const data = await response.json();
        renderSuggestions(data.results || []);
    }

    input.addEventListener("input", () => {
        const query = input.value.trim();
        clearTimeout(timerId);

        if (query.length < 2) {
            hideBox();
            return;
        }

        timerId = setTimeout(() => {
            fetchSuggestions(query).catch((err) => {
                if (err.name !== "AbortError") {
                    console.error(err);
                    hideBox();
                }
            });
        }, 200);
    });

    document.addEventListener("click", (event) => {
        if (!form.contains(event.target)) {
            hideBox();
        }
    });

    input.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            hideBox();
        }
    });
});