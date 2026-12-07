
document.querySelectorAll("[data-confirm-delete]").forEach((form) => {
    form.addEventListener("submit", (event) => {
        const confirmed = window.confirm(
            "Delete this article?"
        );

        if (!confirmed) {
            event.preventDefault();
        }
    });
});
