from models import WasteBatch
from extensions import db


def find_representative(batch_id):
    batch = db.session.get(WasteBatch, batch_id)

    if batch is None:
        return None

    if batch.group_representative_id is None:
        batch.group_representative_id = batch.id
        db.session.commit()
        return batch.id

    current = batch
    path = []

    while current.group_representative_id != current.id:
        path.append(current)

        representative = db.session.get(WasteBatch, current.group_representative_id)

        if representative is None:
            current.group_representative_id = current.id
            break

        current = representative

    root_id = current.id

    for item in path:
        item.group_representative_id = root_id

    if path:
        db.session.commit()

    return root_id


def union(batch_id_a, batch_id_b):
    root_a = find_representative(batch_id_a)
    root_b = find_representative(batch_id_b)

    if root_a is None or root_b is None:
        return None

    if root_a == root_b:
        return root_a

    root_a_batch = db.session.get(WasteBatch, root_a)
    root_b_batch = db.session.get(WasteBatch, root_b)

    if root_a_batch.id < root_b_batch.id:
        winner = root_a_batch
        loser = root_b_batch
    else:
        winner = root_b_batch
        loser = root_a_batch

    loser.group_representative_id = winner.id

    db.session.commit()

    return winner.id


def can_auto_union(batch_a, batch_b):
    return (
        batch_a.department_id == batch_b.department_id
        and batch_a.category_id == batch_b.category_id
        and batch_a.collection_cycle_id == batch_b.collection_cycle_id
    )


def maybe_union(new_batch):
    matches = WasteBatch.query.filter(
        WasteBatch.id != new_batch.id,
        WasteBatch.department_id == new_batch.department_id,
        WasteBatch.category_id == new_batch.category_id,
        WasteBatch.collection_cycle_id == new_batch.collection_cycle_id,
    ).all()

    if not matches:
        if new_batch.group_representative_id != new_batch.id:
            new_batch.group_representative_id = new_batch.id
            db.session.commit()

        return new_batch.id

    root_id = find_representative(new_batch.id)

    for match in matches:
        if can_auto_union(new_batch, match):
            root_id = union(new_batch.id, match.id)

    return root_id


def get_group(batch_id):
    """Return every member of a DSU set, including indirect descendants.

    Parent pointers can form chains after multiple unions. Traverse the
    reverse parent edges rather than selecting only direct children of the
    representative.
    """
    root_id = find_representative(batch_id)

    if root_id is None:
        return []

    group_ids = {root_id}
    frontier = [root_id]

    while frontier:
        children = WasteBatch.query.filter(
            WasteBatch.group_representative_id.in_(frontier),
            WasteBatch.id.notin_(group_ids),
        ).all()

        frontier = [batch.id for batch in children]
        group_ids.update(frontier)

    return WasteBatch.query.filter(
        WasteBatch.id.in_(group_ids)
    ).order_by(WasteBatch.id).all()


def get_all_groups():
    batches = WasteBatch.query.order_by(WasteBatch.id).all()

    groups = {}

    for batch in batches:
        root_id = find_representative(batch.id)

        if root_id is None:
            continue

        groups.setdefault(root_id, []).append(batch.id)

    return groups