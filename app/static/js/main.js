
const urlInput = document.getElementById("urlInput");
const customAliasInput = document.getElementById("customAlias");
const shortenBtn = document.getElementById("shortenBtn");
const message = document.getElementById("message");
const resultBox = document.getElementById("resultBox");
const shortUrl = document.getElementById("shortUrl");
const copyBtn = document.getElementById("copyBtn");


function showMessage(text, type = "danger") {
    message.textContent = text;
    message.className = `mt-3 text-start text-${type}`;
}


function isValidUrl(value) {
    try {
        const parsed = new URL(value);

        return (
            ["http:", "https:"].includes(parsed.protocol) &&
            parsed.hostname.includes(".")
        );

    } catch {
        return false;
    }
}


function isValidAlias(value) {
    return (
        value.length >= 3 &&
        value.length <= 16 &&
        /^[a-zA-Z0-9]+(-[a-zA-Z0-9]+)*$/.test(value)
    );
}


async function shortenURL() {

    const url = urlInput.value.trim();
    const customAlias = customAliasInput.value.trim();

    message.textContent = "";
    resultBox.classList.add("d-none");

    // Validate original URL
    if (!url) {
        showMessage("Please enter a URL.");
        urlInput.focus();
        return;
    }

    if (!isValidUrl(url)) {
        showMessage("Enter a valid HTTP or HTTPS URL.");
        urlInput.focus();
        return;
    }

    // Validate custom alias if provided
    if (customAlias && !isValidAlias(customAlias)) {
        showMessage(
            "Custom alias must contain 3–16 letters, numbers or hyphens. It cannot start or end with a hyphen."
        );

        customAliasInput.focus();
        return;
    }

    // Loading state
    shortenBtn.disabled = true;

    shortenBtn.innerHTML = `
        <span class="spinner-border spinner-border-sm me-2"
              aria-hidden="true"></span>
        Creating...
    `;

    try {

        const requestData = {
            url: url
        };

        // Send custom alias only when provided
        if (customAlias) {
            requestData.custom_alias = customAlias;
        }

        const response = await fetch("/api/shorten", {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(requestData)
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.error || "Unable to shorten URL."
            );
        }

        // Display generated short URL
        shortUrl.value = data.data.short_url;

        resultBox.classList.remove("d-none");

        showMessage(
            customAlias
                ? "Custom short URL created successfully!"
                : "Short URL created successfully!",
            "success"
        );

    } catch (error) {

        showMessage(error.message);

    } finally {

        shortenBtn.disabled = false;
        shortenBtn.textContent = "Shorten URL";
    }
}


// Shorten button
shortenBtn.addEventListener("click", shortenURL);


// Enter key support
urlInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        event.preventDefault();
        shortenURL();
    }
});

customAliasInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        event.preventDefault();
        shortenURL();
    }
});


// Copy generated URL
copyBtn.addEventListener("click", async () => {

    if (!shortUrl.value) return;

    try {

        await navigator.clipboard.writeText(shortUrl.value);

        copyBtn.textContent = "Copied!";
        copyBtn.classList.add("copy-success");

        setTimeout(() => {

            copyBtn.textContent = "Copy";
            copyBtn.classList.remove("copy-success");

        }, 1800);

    } catch {

        shortUrl.select();

        showMessage(
            "Copy unavailable. Select and copy the URL manually."
        );
    }
});


// Reset old result when inputs change
urlInput.addEventListener("input", () => {
    resultBox.classList.add("d-none");
    message.textContent = "";
});

customAliasInput.addEventListener("input", () => {
    resultBox.classList.add("d-none");
    message.textContent = "";
});
