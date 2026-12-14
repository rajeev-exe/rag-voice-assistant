"""Read-only chunk inspection utilities; no inferred section labels."""
from collections import Counter

def shared_boundary(previous, current):
    """Return the exact common suffix/prefix in words, bounded by chunk lengths."""
    left, right = previous.split(), current.split()
    for n in range(min(len(left),len(right)), 0, -1):
        if left[-n:] == right[:n]: return ' '.join(right[:n]), ' '.join(right[n:])
    return '', current

def chunk_length_histogram(chunks, width=50):
    if width <= 0: raise ValueError('width must be positive')
    counts=Counter((len(c.text.split())//width)*width for c in chunks)
    return {f'{start}–{start+width-1}':counts[start] for start in sorted(counts)}
