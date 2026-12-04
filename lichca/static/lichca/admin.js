"use strict";

// Enhance the native admin without making its content depend on JavaScript.
document.addEventListener("DOMContentLoaded", () => {
    const results = document.querySelector("#changelist .results");
    if (results) {
        results.tabIndex = 0;
        results.setAttribute("role", "region");
        results.setAttribute("aria-label", "Bảng dữ liệu, có thể cuộn ngang");
        const hint = document.createElement("p");
        hint.className = "dt05-table-hint";
        hint.textContent = "Cuộn ngang bảng để xem đầy đủ các cột.";
        results.before(hint);
    }

    const filters = document.querySelector("#changelist-filter");
    const heading = filters?.querySelector("h2");
    if (heading) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "dt05-filter-toggle";
        const update = (expanded) => {
            filters.classList.toggle("dt05-filter-collapsed", !expanded);
            button.setAttribute("aria-expanded", String(expanded));
            button.textContent = expanded ? "Thu gọn" : "Mở bộ lọc";
        };
        update(!window.matchMedia("(max-width: 767px)").matches);
        button.addEventListener("click", () => update(button.getAttribute("aria-expanded") !== "true"));
        heading.append(button);
    }

    const normalize = (value) => value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase().trim();
    const directory = document.querySelector(".dt05-directory-tools");
    if (directory) {
        const search = directory.querySelector("input[type=search]");
        const buttons = [...directory.querySelectorAll("[data-category-filter]")];
        const groups = [...document.querySelectorAll("[data-directory-group]")];
        const empty = document.querySelector(".dt05-directory-empty");
        let category = "all";
        const filter = () => {
            const query = normalize(search.value);
            let count = 0;
            let groupCount = 0;
            groups.forEach((group) => {
                const selected = category === "all" || category === group.dataset.directoryGroup;
                let matches = 0;
                group.querySelectorAll("[data-directory-item]").forEach((item) => {
                    const visible = selected && normalize(item.dataset.searchValue).includes(query);
                    item.hidden = !visible;
                    if (visible) matches += 1;
                });
                group.hidden = matches === 0;
                if (matches) groupCount += 1;
                count += matches;
            });
            buttons.forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.categoryFilter === category)));
            empty.hidden = count > 0;
            directory.querySelector(".dt05-directory-results").textContent = `${count} mục trong ${groupCount} nhóm`;
        };
        const reset = () => { category = "all"; search.value = ""; filter(); };
        search.addEventListener("input", filter);
        search.addEventListener("keydown", (event) => {
            if (event.key === "Escape") { event.preventDefault(); reset(); }
        });
        buttons.forEach((button) => button.addEventListener("click", () => {
            category = button.dataset.categoryFilter;
            filter();
        }));
        document.querySelector(".dt05-clear-search").addEventListener("click", () => { reset(); search.focus(); });
        document.addEventListener("keydown", (event) => {
            if (event.key === "/" && !event.ctrlKey && !event.altKey && !event.metaKey && !event.target.closest("input, textarea, select, [contenteditable]")) {
                event.preventDefault();
                search.focus();
            }
        });
        directory.hidden = false;
        filter();
    }

    const navigation = document.querySelector("#nav-sidebar");
    const menu = document.querySelector(".dt05-mobile-menu");
    if (navigation && menu) {
        const main = document.querySelector("#main");
        const mobile = window.matchMedia("(max-width: 767px)");
        const updateMenu = (expanded) => {
            main.classList.toggle("dt05-mobile-nav-open", expanded);
            menu.setAttribute("aria-expanded", String(expanded));
            navigation.setAttribute("aria-expanded", String(mobile.matches ? expanded : main.classList.contains("shifted")));
        };
        main.classList.add("dt05-nav-enhanced");
        menu.hidden = false;
        updateMenu(false);
        menu.addEventListener("click", () => updateMenu(menu.getAttribute("aria-expanded") !== "true"));
        mobile.addEventListener("change", () => updateMenu(false));
        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && mobile.matches && menu.getAttribute("aria-expanded") === "true") {
                updateMenu(false);
                menu.focus();
            }
        });
        const navSearch = navigation.querySelector("#nav-filter");
        const navGroups = [...navigation.querySelectorAll(".dt05-nav-group")];
        const activeGroup = navigation.querySelector(".current-model")?.closest(".dt05-nav-group") || navGroups[0];
        const openGroups = new Set(activeGroup ? [activeGroup] : []);
        const setGroupOpen = (group, expanded) => {
            group.querySelector("table").hidden = !expanded;
            group.querySelector("[data-nav-group-toggle]").setAttribute("aria-expanded", String(expanded));
        };
        navGroups.forEach((group) => {
            setGroupOpen(group, openGroups.has(group));
            group.querySelector("[data-nav-group-toggle]").addEventListener("click", () => {
                const expanded = group.querySelector("table").hidden;
                expanded ? openGroups.add(group) : openGroups.delete(group);
                setGroupOpen(group, expanded);
            });
        });
        const filterNavigation = () => {
            const query = normalize(navSearch.value);
            let count = 0;
            navGroups.forEach((group) => {
                let matches = 0;
                group.querySelectorAll("tr").forEach((row) => {
                    const visible = normalize(row.textContent).includes(query);
                    row.style.display = visible ? "" : "none";
                    if (visible) matches += 1;
                });
                group.hidden = matches === 0;
                setGroupOpen(group, Boolean(query && matches) || (!query && openGroups.has(group)));
                count += matches;
            });
            navigation.querySelector(".dt05-nav-no-results").hidden = count > 0 || !query;
        };
        navSearch.addEventListener("input", filterNavigation);
        navSearch.addEventListener("keyup", filterNavigation);
        navSearch.addEventListener("change", filterNavigation);
        filterNavigation();
    }

    const tones = {
        "Nháp": "neutral", "Đã gỡ": "neutral", "Đã hủy": "neutral",
        "Đã công bố": "success", "Đã xếp": "success", "Đã duyệt": "success", "Đã xác nhận": "success",
        "Chờ công bố lại": "warning", "Chờ quản lý": "warning", "Chờ đối tác": "warning", "Chờ xác nhận": "warning",
        "Không hợp lệ": "danger", "Từ chối": "danger", "Đối tác từ chối": "danger", "Đã trả lại": "danger",
    };
    document.querySelectorAll("#result_list .field-status, #result_list .field-state").forEach((cell) => {
        const label = cell.textContent.trim();
        if (!tones[label] || cell.querySelector("a")) return;
        const badge = document.createElement("span");
        badge.className = "dt05-status";
        badge.dataset.tone = tones[label];
        badge.textContent = label;
        cell.replaceChildren(badge);
    });
});
