// Delete Confirmation

function confirmDelete(message = "Are you sure you want to delete this item?") {
    return confirm(message);
}

// Highlight Active Sidebar Link

const current = window.location.pathname;

document.querySelectorAll(".sidebar a").forEach(link => {

    if (link.getAttribute("href") === current) {
        link.classList.add("active");
    }

});