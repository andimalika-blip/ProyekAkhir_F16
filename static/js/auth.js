// Passwords remain hidden by default. Toggle each field independently.
document.querySelectorAll('.password_toggle').forEach((toggle) => {
    const password_input = document.getElementById(toggle.getAttribute('data_password_target'));
    if (!password_input) return;
    const field_label = document.querySelector(`label[for="${password_input.id}"]`).textContent.trim().toLowerCase();
    toggle.hidden = false;
    toggle.addEventListener('click', () => {
        const show_password = password_input.type === 'password';
        password_input.type = show_password ? 'text' : 'password';
        toggle.textContent = show_password ? 'Hide' : 'Show';
        toggle.setAttribute('aria-label', `${show_password ? 'Hide' : 'Show'} ${field_label}`);
    });
});
