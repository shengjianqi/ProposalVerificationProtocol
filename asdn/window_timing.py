"""Exact message lengths for one three-pair question after a public update."""
from itertools import product

from .minimal_windows import answer_vector, bits, single_peak, spectrum
from .window_blocks import layout
from .window_bound import certify


def before(old_vector, incoming, read):
    """Finish consulting the archive without knowing the chosen start."""
    return old_vector + (not (incoming or read(8)),)


def after(odd_drops, incoming, start, read):
    """The start is known. Read only if the known endpoint does not drop."""
    if start == 8:
        return not (incoming or read(8))
    return not (odd_drops[start // 2] or read(start + start % 2))


def verify():
    histories = list(product((False, True), repeat=9))
    old = [answer_vector(spectrum(h)[::2], 3) for h in histories]
    old_book = sorted(set(old))
    joint = [v + (not h[-1],) for h, v in zip(histories, old)]
    joint_book = sorted(set(joint))
    # The last coordinate in joint is the new verdict when incoming is False.
    trials = early = late = 0
    for h, v, u in zip(histories, old, joint):
        no_read_id, early_id, late_id = joint_book.index(u), old_book.index(v), h[1::2]
        for incoming in (False, True):
            values = spectrum(h + (incoming,))
            decoded = joint_book[no_read_id]
            plain = decoded[:-1] + (decoded[-1] and not incoming,)
            early_reads = []

            def read_early(i):
                early_reads.append(i)
                return h[i]

            prepared = before(old_book[early_id], incoming, read_early)
            for start in range(9):
                late_reads = []

                def read_late(i):
                    late_reads.append(i)
                    return h[i]

                selected = after(late_id, incoming, start, read_late)
                truth = single_peak(values[2*start:2*start+6])
                if not plain[start] == prepared[start] == selected == truth:
                    raise AssertionError((h, incoming, start))
                if len(early_reads) > 1 or len(late_reads) > 1:
                    raise AssertionError("too many probes")
                trials += 1
                early += len(early_reads)
                late += len(late_reads)

    # Holding the incoming bit at zero forces every vector in joint_book.
    # An early probe yields at most two transcripts per message.
    upper = bits(joint_book), bits(old_book), len(histories[0][1::2])
    lower = bits(joint_book), bits(joint_book)-1, certify()[2]
    if upper != lower:
        raise AssertionError("unmatched bounds")
    return (len(old_book), len(joint_book)), upper, (trials, early, late)


if __name__ == "__main__":
    sizes, costs, counts = verify()
    print("Distinct vectors (old, with public non-drop):", sizes)
    print("Minimum bits (no read, early, late):", costs)
    print("Single-question cases, early reads, late reads:", counts)
    print("47 old joins, block construction uses", (layout(47)[-1]-1).bit_length(), "bits")
