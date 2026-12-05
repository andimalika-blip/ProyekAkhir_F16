(function () {
    "use strict";

    var stepper = document.querySelector("[data-tutorial-stepper]");
    if (!stepper) {
        return;
    }

    var cards = Array.prototype.slice.call(
        stepper.querySelectorAll("[data-step-card]")
    );
    var segments = Array.prototype.slice.call(
        stepper.querySelectorAll("[data-progress-segment]")
    );
    var statusText = stepper.querySelector("[data-step-status]");
    var controls = stepper.querySelector("[data-step-controls]");
    var prevBtn = stepper.querySelector("[data-step-prev]");
    var nextBtn = stepper.querySelector("[data-step-next]");
    var nextLabel = stepper.querySelector("[data-step-next-label]");

    if (!cards.length || !controls || !prevBtn || !nextBtn) {
        return;
    }

    var totalSteps = cards.length;
    var finishUrl = stepper.getAttribute("data-finish-url") || "";
    var finishLabel = stepper.getAttribute("data-finish-label") || "Finish";
    var currentIndex = 0;

    var params = new URLSearchParams(window.location.search);
    var requestedStep = parseInt(params.get("step") || "1", 10);
    if (!isNaN(requestedStep) && requestedStep >= 1 && requestedStep <= totalSteps) {
        currentIndex = requestedStep - 1;
    }

    stepper.classList.add("is_stepper_ready");
    controls.hidden = false;

    function renderStep(shouldScroll) {
        cards.forEach(function (card, index) {
            var active = index === currentIndex;
            card.classList.toggle("is_active", active);
            card.hidden = !active;
        });

        segments.forEach(function (segment, index) {
            segment.classList.toggle("is_filled", index <= currentIndex);
        });

        if (statusText) {
            statusText.textContent = "Step " + (currentIndex + 1) + " of " + totalSteps;
        }

        prevBtn.disabled = currentIndex === 0;

        if (nextLabel) {
            nextLabel.textContent =
                currentIndex === totalSteps - 1 ? finishLabel : "Next";
        }

        if (shouldScroll) {
            var rect = stepper.getBoundingClientRect();
            if (rect.top < 0) {
                stepper.scrollIntoView({ behavior: "smooth", block: "start" });
            }
        }
    }

    prevBtn.addEventListener("click", function () {
        if (currentIndex > 0) {
            currentIndex -= 1;
            renderStep(true);
        }
    });

    nextBtn.addEventListener("click", function () {
        if (currentIndex < totalSteps - 1) {
            currentIndex += 1;
            renderStep(true);
        } else if (finishUrl) {
            window.location.href = finishUrl;
        }
    });

    renderStep(false);
})();
