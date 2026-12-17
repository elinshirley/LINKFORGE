
const tableBody = document.getElementById("urlTableBody");
const searchInput = document.getElementById("searchInput");
const statusFilter = document.getElementById("statusFilter");
const searchBtn = document.getElementById("searchBtn");
const messageBox = document.getElementById("dashboardMessage");

const totalLinks = document.getElementById("totalLinks");
const activeLinks = document.getElementById("activeLinks");
const totalClicks = document.getElementById("totalClicks");

const paginationInfo = document.getElementById("paginationInfo");
const previousBtn = document.getElementById("previousBtn");
const nextBtn = document.getElementById("nextBtn");

let currentPage = 1;
let totalPages = 1;


function showDashboardMessage(message, type = "danger") {
    messageBox.textContent = message;
    messageBox.className = `mb-3 text-${type}`;
}


function createCell(value) {
    const cell = document.createElement("td");
    cell.textContent = value;
    return cell;
}


function createActionButton(label, className, callback) {
    const button = document.createElement("button");

    button.type = "button";
    button.textContent = label;
    button.className = `btn btn-sm ${className} me-1 mb-1`;
    button.addEventListener("click", callback);

    return button;
}


async function fetchJson(url, options = {}) {
    const response = await fetch(url, options);

    const result = await response.json();

    if (!response.ok) {
        if (response.status === 401) {
            window.location.href = "/login";
            throw new Error("Please log in again.");
        }

        throw new Error(
            result.error || "Something went wrong."
        );
    }

    return result;
}


// LOAD LINKS

async function loadLinks() {

    tableBody.innerHTML = "";

    const params = new URLSearchParams({
        search: searchInput.value.trim(),
        status: statusFilter.value,
        page: currentPage,
        per_page: 10
    });

    try {

        const result = await fetchJson(`/api/urls?${params}`);

        const links = result.data;
        const pagination = result.pagination;

        totalPages = Math.max(pagination.pages, 1);

        totalLinks.textContent = pagination.total;

        await loadStatistics();

        if (links.length === 0) {

            const row = document.createElement("tr");
            const cell = createCell("No links found.");

            cell.colSpan = 6;
            cell.className = "text-center py-4 text-secondary";

            row.appendChild(cell);
            tableBody.appendChild(row);
        }

        links.forEach(link => {

            const row = document.createElement("tr");

            // SHORT LINK

            const shortCell = document.createElement("td");
            const shortAnchor = document.createElement("a");

            shortAnchor.href = link.short_url;
            shortAnchor.textContent = link.short_code;
            shortAnchor.target = "_blank";
            shortAnchor.rel = "noopener noreferrer";

            shortCell.appendChild(shortAnchor);


            // ORIGINAL URL

            const originalCell = createCell(link.original_url);
            originalCell.className = "original-url-cell";


            // CLICKS

            const clickCell = createCell(link.click_count);


            // STATUS

            const statusCell = document.createElement("td");
            const statusBadge = document.createElement("span");

            statusBadge.textContent = link.is_active
                ? "Active"
                : "Inactive";

            statusBadge.className = link.is_active
                ? "badge bg-success"
                : "badge bg-secondary";

            statusCell.appendChild(statusBadge);


            // CREATED DATE

            const createdCell = createCell(
                new Date(link.created_at).toLocaleDateString()
            );


            // ACTIONS

            const actionsCell = document.createElement("td");

            const editButton = createActionButton(
                "Edit",
                "btn-outline-primary",
                () => editLink(link)
            );

            const toggleButton = createActionButton(
                link.is_active ? "Deactivate" : "Activate",
                "btn-outline-warning",
                () => toggleLink(link)
            );

            const qrButton = createActionButton(
                "QR Code",
                "btn-outline-success",
                () => showQrCode(link)
            );

            const deleteButton = createActionButton(
                "Delete",
                "btn-outline-danger",
                () => deleteLink(link)
            );

            actionsCell.append(
                editButton,
                toggleButton,
                qrButton,
                deleteButton
            );


            row.append(
                shortCell,
                originalCell,
                clickCell,
                statusCell,
                createdCell,
                actionsCell
            );

            tableBody.appendChild(row);
        });


        paginationInfo.textContent =
            `Page ${pagination.page} of ${totalPages} | ${pagination.total} links`;

        previousBtn.disabled = currentPage <= 1;
        nextBtn.disabled = currentPage >= totalPages;

        messageBox.textContent = "";


    } catch (error) {

        showDashboardMessage(error.message);

        tableBody.innerHTML = "";

        const row = document.createElement("tr");
        const cell = createCell("Unable to load links.");

        cell.colSpan = 6;
        cell.className = "text-center py-4";

        row.appendChild(cell);
        tableBody.appendChild(row);
    }
}


// LOAD DASHBOARD STATISTICS

async function loadStatistics() {

    try {

        const result = await fetchJson(
            "/api/analytics/summary"
        );

        const stats = result.data;

        totalLinks.textContent = stats.total_links;
        activeLinks.textContent = stats.active_links;
        totalClicks.textContent = stats.total_clicks;

    } catch (error) {

        activeLinks.textContent = "—";
        totalClicks.textContent = "—";

        console.error("Statistics error:", error);
    }
}


// EDIT LINK

async function editLink(link) {

    const newUrl = prompt(
        "Enter the new original URL:",
        link.original_url
    );

    if (newUrl === null) return;

    try {

        const result = await fetchJson(
            `/api/urls/${link.id}`,
            {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    original_url: newUrl.trim()
                })
            }
        );

        showDashboardMessage(
            result.message,
            "success"
        );

        await loadLinks();

    } catch (error) {

        showDashboardMessage(error.message);
    }
}


// ACTIVATE / DEACTIVATE LINK

async function toggleLink(link) {

    const action = link.is_active
        ? "deactivate"
        : "activate";

    if (!confirm(`Are you sure you want to ${action} this link?`)) {
        return;
    }

    try {

        const result = await fetchJson(
            `/api/urls/${link.id}/status`,
            {
                method: "PATCH",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    is_active: !link.is_active
                })
            }
        );

        showDashboardMessage(
            result.message,
            "success"
        );

        await loadLinks();

    } catch (error) {

        showDashboardMessage(error.message);
    }
}


// DELETE LINK

async function deleteLink(link) {

    if (!confirm(
        `Permanently delete the link ${link.short_code}?`
    )) {
        return;
    }

    try {

        const result = await fetchJson(
            `/api/urls/${link.id}`,
            {
                method: "DELETE"
            }
        );

        showDashboardMessage(
            result.message,
            "success"
        );

        await loadLinks();

    } catch (error) {

        showDashboardMessage(error.message);
    }
}


// QR CODE

function showQrCode(link) {

    const qrPreview = document.getElementById("qrPreview");
    const qrShortUrl = document.getElementById("qrShortUrl");
    const downloadQrBtn = document.getElementById("downloadQrBtn");

    const qrEndpoint = `/api/urls/${link.id}/qr`;

    qrPreview.src = qrEndpoint;
    qrShortUrl.textContent = link.short_url;

    downloadQrBtn.href = `${qrEndpoint}?download=1`;

    const modalElement = document.getElementById("qrModal");

    const modal = bootstrap.Modal.getOrCreateInstance(
        modalElement
    );

    modal.show();
}


// SEARCH

searchBtn.addEventListener("click", () => {
    currentPage = 1;
    loadLinks();
});


searchInput.addEventListener("keydown", event => {

    if (event.key === "Enter") {
        currentPage = 1;
        loadLinks();
    }
});


// STATUS FILTER

statusFilter.addEventListener("change", () => {
    currentPage = 1;
    loadLinks();
});


// PAGINATION

previousBtn.addEventListener("click", () => {

    if (currentPage > 1) {
        currentPage--;
        loadLinks();
    }
});


nextBtn.addEventListener("click", () => {

    if (currentPage < totalPages) {
        currentPage++;
        loadLinks();
    }
});


// INITIAL LOAD

loadLinks();
