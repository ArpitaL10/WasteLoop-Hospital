from services.dsu import DSU


def test_union_two_disjoint_sets():
    dsu = DSU()

    dsu.make_set(1)
    dsu.make_set(2)

    dsu.union(1, 2)

    assert dsu.find(1) == dsu.find(2)


def test_union_three_sets_transitively():
    dsu = DSU()

    dsu.union(1, 2)
    dsu.union(2, 3)

    assert dsu.find(1) == dsu.find(2)
    assert dsu.find(2) == dsu.find(3)
    assert dsu.find(1) == dsu.find(3)


def test_find_returns_same_root_after_chain():
    dsu = DSU()

    dsu.union(1, 2)
    dsu.union(2, 3)
    dsu.union(3, 4)

    root = dsu.find(1)

    assert dsu.find(2) == root
    assert dsu.find(3) == root
    assert dsu.find(4) == root


def test_union_is_idempotent():
    dsu = DSU()

    dsu.union(1, 2)

    root_before = dsu.find(1)

    dsu.union(1, 2)
    dsu.union(2, 1)

    root_after = dsu.find(1)

    assert root_before == root_after
    assert dsu.find(2) == root_after