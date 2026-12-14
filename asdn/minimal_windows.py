"""Exact finite handoff costs for constructed spectra. Run python -m asdn.minimal_windows."""
from itertools import product


def spectrum(drops):
    """Construct one spectrum for each possible pattern of joins."""
    scale = 1
    values = [scale, 2 * scale]
    for drop in drops:
        scale *= 1 if drop else 2
        values.extend([scale, 2 * scale])
    return tuple(values)


def single_peak(values):
    """Check the definition directly, allowing plateaus and endpoint peaks."""
    return any(
        all(values[i] <= values[i + 1] for i in range(k))
        and all(values[i] >= values[i + 1] for i in range(k, len(values) - 1))
        for k in range(len(values))
    )


def answer_vector(scales, width):
    """All answers for one width, in order of increasing window start."""
    if type(width) is not int or not 2 <= width <= len(scales):
        raise ValueError("width must be an integer from 2 through the pair count")
    if not all(s > 0 for s in scales):
        raise ValueError("all pair scales must be positive")
    drops = tuple(b < 2 * a for a, b in zip(scales, scales[1:]))
    return tuple(
        not any(drops[i:i + width - 1]) for i in range(len(scales) - width + 1)
    )


def codebooks(n):
    """Enumerate and cross-check small cases. Cost grows exponentially in n."""
    if type(n) is not int or n < 2:
        raise ValueError("need at least two pairs")
    books = {width: set() for width in range(2, n + 1)}
    for drops in product((False, True), repeat=n - 1):
        values = spectrum(drops)
        for width, book in books.items():
            direct = tuple(
                single_peak(values[2*i:2*(i + width)]) for i in range(n - width + 1)
            )
            if direct != answer_vector(values[::2], width):
                raise AssertionError((values, width, direct))
            book.add(direct)
    return {w: sorted(book) for w, book in books.items()}


def bits(book):
    """Fixed-length message size for a nonempty public codebook."""
    if not book:
        raise ValueError("empty codebook")
    return (len(book) - 1).bit_length()


if __name__ == "__main__":
    print("pairs | answer counts for widths 2 through n | minimum bits in that order")
    for n in range(2, 11):
        books = codebooks(n)
        print(n, [len(b) for b in books.values()], [bits(b) for b in books.values()])

    # The transmitter sees the scales before the receiver chooses its start.
    book = books[3]
    scales = (1, 2, 4, 4, 8, 16, 32, 32, 64, 128)
    message = book.index(answer_vector(scales, 3))
    print("width 3 message", format(message, f"0{bits(book)}b"))
    for start in (0, 1):
        print("zero-based start", start, "single peak", book[message][start])
