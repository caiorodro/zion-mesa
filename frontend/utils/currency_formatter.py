def format_currency(value: float) -> str:
    value = float(value)

    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    if value < 0:
        return f"R$ ({formatted[1:]})"

    return f"R$ {formatted}"
