# one edit-distance definition used by every model family
# One edit-distance definition for every model family.

def levenshtein(left, right):
    """Classic Levenshtein distance. Insert, delete, and substitute each cost 1."""
    if left is None:
        left = ""
    if right is None:
        right = ""
    if left == right:
        return 0
    if not left:
        return len(right)
    if not right:
        return len(left)
    previous = list(range(len(right) + 1))
    for i, left_char in enumerate(left, start=1):
        current = [i]
        for j, right_char in enumerate(right, start=1):
            insert_cost = current[j - 1] + 1
            delete_cost = previous[j] + 1
            replace_cost = previous[j - 1] + (left_char != right_char)
            current.append(min(insert_cost, delete_cost, replace_cost))
        previous = current
    return previous[-1]
