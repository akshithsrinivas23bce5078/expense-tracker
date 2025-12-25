import pandas as pd


def predict_next_month(expenses):
    """
    expenses: list of dicts
    Example: [{'amount': 200}, {'amount': 150}, {'amount': 300}]
    """

    # Need at least 2 data points
    if len(expenses) < 2:
        return None

    # Convert to DataFrame
    df = pd.DataFrame(expenses)

    # Create a simple time index
    df['t'] = range(len(df))

    X = df[['t']]
    y = df['amount']

    # Train model — import heavy ML libs only when needed
    try:
        import numpy as np
        from sklearn.linear_model import LinearRegression
    except Exception:
        # If ML dependencies are not available, skip prediction
        return None

    model = LinearRegression()
    model.fit(X, y)

    # Predict next step
    next_t = np.array([[len(df)]])
    prediction = model.predict(next_t)[0]

    # Avoid negative prediction
    return max(0, float(prediction))
