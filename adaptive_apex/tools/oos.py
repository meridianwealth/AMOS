def purged_splits(n:int, min_splits:int=6):
    # returns list of (train_end, test_end) indices as a stub; real impl can be swapped later
    splits=[]
    step=max(1, n//(min_splits+1))
    for i in range(1, min_splits+1):
        train_end=i*step
        test_end=min(n, train_end+step)
        splits.append((train_end, test_end))
    return splits
