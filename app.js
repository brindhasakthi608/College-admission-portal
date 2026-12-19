
document.addEventListener("DOMContentLoaded", function () {

    // Form validation
    const forms = document.querySelectorAll("form");

    forms.forEach(function (form) {

        form.addEventListener("submit", function (event) {

            if (!form.checkValidity()) {
                event.preventDefault();
                form.reportValidity();
                return;
            }

            const button = form.querySelector("button[type='submit']");

            if (button) {
                button.textContent = "Please wait...";
                button.disabled = true;
            }

        });

    });

});
