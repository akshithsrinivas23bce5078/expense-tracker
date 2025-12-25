function filterByMonth() {
    const monthInput = document.getElementById("month");

    if (!monthInput || !monthInput.value) {
        return;
    }

    window.location.href = "/?month=" + monthInput.value;
}
