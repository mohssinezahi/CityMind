def select_neighbors(similarities, k=5, threshold=0.):
    if k < 1 or not 0 <= threshold <= 1:
        raise ValueError('K doit être positif et le seuil compris entre 0 et 1.')
    return sorted(((key, float(value)) for key, value in similarities.items()
                   if value > 0 and value >= threshold), key=lambda x: (-x[1], str(x[0])))[:k]
