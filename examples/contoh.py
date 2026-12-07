"""Contoh program Python untuk dicoba di Sintaka."""

from math import sqrt


def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)


def ringkas(data):
    hasil = []
    for item in data:
        if isinstance(item, (int, float)) and item >= 0:
            hasil.append(sqrt(item))
        else:
            hasil.append(None)
    return hasil


nilai = [1, 4, 9, 16, 25]
akar = ringkas(nilai)

print(f"Akar dari {nilai}:")
print(akar)

for i, v in enumerate(akar):
    if v is not None and v > 3:
        print(i, v)
