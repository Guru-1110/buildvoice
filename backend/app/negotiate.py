def offer(quantity: int, stock: int, price: int, credit: int, step: int) -> int:
    affordable = credit * 1000 // price
    return max(0, min(quantity, stock, affordable) // step * step)
