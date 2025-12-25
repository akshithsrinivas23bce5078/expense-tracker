function renderExpenseChart(labels, data, canvasId = 'expenseChart') {
    const canvas = document.getElementById(canvasId);

    if (!canvas) {
        console.error(`❌ canvas ${canvasId} not found`);
        return;
    }

    const ctx = canvas.getContext("2d");

    new Chart(ctx, {
        type: "pie",
        data: {
            labels: labels,
            datasets: [{
                label: "Amount",
                data: data,
                backgroundColor: [
                    "#4CAF50",
                    "#FF9800",
                    "#2196F3",
                    "#E91E63",
                    "#9C27B0",
                    "#00BCD4",
                    "#FFC107",
                    "#8BC34A"
                ]
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false
        }
    });
}
